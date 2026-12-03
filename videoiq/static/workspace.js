'use strict';
const $ = id => document.getElementById(id);
let active = null;
let generation = 0;
let poll;
const player = $('player');

async function api(path, options) {
  const response = await fetch(path, options);
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(typeof error.detail === 'string' ? error.detail : `Request failed (${response.status}).`);
  }
  return response.status === 204 ? null : response.json();
}

function stamp(seconds) {
  const whole = Math.floor(seconds);
  return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, '0')}.${String(Math.round(seconds * 1000) % 1000).padStart(3, '0')}`;
}

function seek(time) {
  if (player.readyState < 1) {
    $('playback-error').textContent = 'Wait for playable media before seeking.';
    return;
  }
  player.currentTime = time;
  player.focus();
}

function node(tag, text, cls) {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;
  if (cls) element.className = cls;
  return element;
}

function seekButton(time) {
  const button = node('button', stamp(time));
  button.type = 'button';
  button.setAttribute('aria-label', `Seek to ${stamp(time)}`);
  button.onclick = () => seek(time);
  return button;
}

function record(item) {
  const row = node('div', undefined, 'record');
  const body = node('div');
  body.append(node('small', item.modality), node('span', item.excerpt || item.text || 'Sampled frame'));
  if (item.modality === 'frame') {
    const image = node('img');
    image.src = `/videos/${item.video_id}/frames/${item.id}`;
    image.alt = `Sampled frame at ${stamp(item.start)}`;
    image.width = 180;
    image.loading = 'lazy';
    body.append(image);
  }
  row.append(seekButton(item.start), body);
  return row;
}

async function library() {
  const videos = await api('/videos');
  $('library').replaceChildren(...videos.map(video => {
    const button = node('button', video.name, 'library-item');
    button.type = 'button';
    button.setAttribute('aria-current', String(active === video.id));
    button.append(node('small', `${stamp(video.metadata.duration)} · ${video.status}`));
    button.onclick = () => select(video.id);
    return button;
  }));
}

async function select(id) {
  clearTimeout(poll);
  active = id;
  const ticket = ++generation;
  $('welcome').hidden = true;
  $('workspace').hidden = false;
  $('analysis').hidden = true;
  $('video-name').textContent = 'Loading video';
  $('answer').replaceChildren();
  $('answer-message').textContent = '';
  $('playback-error').textContent = '';
  player.src = `/videos/${id}/media`;
  await refresh(id, ticket);
}

async function refresh(id, ticket) {
  try {
    const video = await api(`/videos/${id}`);
    if (generation !== ticket) return;
    $('video-name').textContent = video.name;
    $('metadata').textContent = `${video.metadata.width} × ${video.metadata.height} · ${video.metadata.video_codec} · ${stamp(video.metadata.duration)}`;
    $('job-status').textContent = video.error || ({
      queued: 'Queued', processing: 'Analyzing media', cancelling: 'Stopping worker',
      ready: 'Analysis ready', cancelled: 'Processing cancelled',
    })[video.status] || video.status;
    $('cancel').hidden = !['queued', 'processing'].includes(video.status);
    $('delete').hidden = ['queued', 'processing', 'cancelling'].includes(video.status);
    $('retry').hidden = !['failed', 'cancelled'].includes(video.status);
    await library();
    if (generation !== ticket) return;
    if (video.status === 'ready') {
      const report = await api(`/videos/${id}/report`);
      if (generation === ticket) render(report);
    } else if (['queued', 'processing', 'cancelling'].includes(video.status)) {
      poll = setTimeout(() => refresh(id, ticket), 900);
    }
  } catch (error) {
    if (generation === ticket) $('job-status').textContent = error.message;
  }
}

function render(report) {
  $('analysis').hidden = false;
  $('summary').replaceChildren(...report.overview.map(record));
  if (!report.overview.length) $('summary').textContent = 'No speech or visible text was indexed.';
  $('highlights').replaceChildren(...report.highlights.map(record));
  $('limitations').textContent = report.limitations.join(' ');
  $('chapters').replaceChildren(...report.chapters.map(chapter => {
    const row = node('div', undefined, 'record');
    row.append(seekButton(chapter.start), node('span', chapter.title));
    return row;
  }));
  $('shots').replaceChildren(...report.shots.map(seekButton));
  $('frames').replaceChildren(...report.evidence.filter(item => item.modality === 'frame').map(item => {
    const button = seekButton(item.start);
    const image = node('img');
    image.src = `/videos/${report.video_id}/frames/${item.id}`;
    image.alt = `Sampled frame at ${stamp(item.start)}`;
    image.loading = 'lazy';
    button.prepend(image);
    return button;
  }));
  $('evidence').replaceChildren(...report.evidence.filter(item => item.modality !== 'frame').map(record));
  $('measurements').replaceChildren(...Object.entries(report.seconds).map(([key, value]) =>
    node('p', `${key} · ${value.toFixed(2)} s`)),
  node('p', `Worker peak RSS · ${(report.peak_rss_bytes / 1048576).toFixed(1)} MiB`));
  $('export').href = `/videos/${report.video_id}/export`;
}

$('upload').onsubmit = async event => {
  event.preventDefault();
  const video = $('upload-video').files[0];
  const transcript = $('upload-transcript').files[0];
  const language = $('upload-language').value;
  const button = event.submitter;
  button.disabled = true;
  $('upload-status').textContent = 'Uploading video…';
  try {
    const data = await api('/videos', {
      method: 'POST', body: new Blob(transcript ? [transcript, video] : [video]),
      headers: {'Content-Type': video.type || 'application/octet-stream',
        'X-Video-Name': encodeURIComponent(video.name), 'X-Subtitle-Bytes': transcript?.size || 0,
        'X-Language': language},
    });
    $('upload-status').textContent = 'Upload received.';
    event.target.reset();
    await select(data.id);
  } catch (error) {
    $('upload-status').textContent = error.message;
  } finally {
    button.disabled = false;
  }
};

for (const name of ['cancel', 'retry', 'delete']) {
  $(name).onclick = async () => {
    if (!active || (name === 'delete' && !confirm('Delete this video and its analysis?'))) return;
    const id = active;
    const ticket = generation;
    clearTimeout(poll);
    try {
      await api(`/videos/${id}${name === 'delete' ? '' : '/' + name}`,
        {method: name === 'delete' ? 'DELETE' : 'POST'});
      if (generation !== ticket) return;
      if (name === 'delete') {
        active = null;
        generation++;
        player.removeAttribute('src');
        player.load();
        $('workspace').hidden = true;
        $('welcome').hidden = false;
        await library();
      } else {
        await refresh(id, ticket);
      }
    } catch (error) {
      if (generation === ticket) $('job-status').textContent = error.message;
    }
  };
}

$('ask').onsubmit = async event => {
  event.preventDefault();
  const ticket = generation;
  $('answer-message').textContent = 'Searching indexed evidence…';
  $('answer').replaceChildren();
  try {
    const result = await api(`/videos/${active}/answer`, {method: 'POST',
      headers: {'Content-Type': 'application/json'}, body: JSON.stringify({question: $('question').value})});
    if (generation !== ticket) return;
    $('answer-message').textContent = result.message + ' ' + result.mode + '.';
    $('answer').replaceChildren(...result.citations.map(record));
  } catch (error) {
    if (generation === ticket) $('answer-message').textContent = error.message;
  }
};

for (const button of document.querySelectorAll('nav button')) {
  button.onclick = () => {
    for (const option of document.querySelectorAll('nav button')) {
      option.setAttribute('aria-pressed', String(option === button));
      $(option.dataset.panel).hidden = option !== button;
    }
  };
}

player.onerror = () => {
  if (active) $('playback-error').textContent = 'This browser could not play the source codec or container. Analysis is available when the worker can decode it.';
};
library().catch(error => { $('upload-status').textContent = error.message; });
api('/assets/benchmark.json').then(data => {
  $('benchmark').replaceChildren(...Object.entries(data.retrieval).map(([mode, result]) =>
    node('p', `${mode} · ${result.full_recovery}/${result.tasks} tasks with all required evidence in top 5`)),
  node('p', `OCR character error rate · ${(data.ocr.cer * 100).toFixed(1)}%`));
}).catch(() => { $('benchmark').textContent = 'No benchmark report is bundled.'; });
