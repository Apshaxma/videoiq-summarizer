# Multimodal retrieval

Each text modality has its own fitted unigram and bigram TF-IDF vectorizer.
Queries call transform with the same fit. Cosine scores are sparse dot products on
L2-normalized vectors. Empty vocabularies and zero matches return an empty list.
Operational indexes live in a three-report LRU and rebuild from SQLite after restart.

Rank fusion sums `1 / (20 + rank)` over eligible lists. The optional visual path
uses a pinned quantized CLIP dual encoder on CPU, one normalized 512-dimensional
projection per frame or query. The model preprocesses aspect-preserving bicubic
resizing with a 224-pixel center crop and CLIP channel normalization. The local
artifact stores float32 vectors with pickle disabled. The text model is cached in
the API process and the vision model lives inside the worker lifetime.

Default Q&A returns source excerpts. Questions about visual appearance produce
candidate frames when CLIP is active or when OCR links relevant frames. The benchmark
measures evidence recovered, including frame candidates, separately from exact
answers. Multiple lexical hits can indicate ambiguity, and lexical overlap alone
leaves open whether an excerpt answers a question.

The independent ablation compared transcript, OCR, temporal expansion and
CLIP in five configurations at the same post-expansion top-five budget.
Temporal expansion recovered four more temporal tasks and CLIP recovered five
appearance frame tasks. With CLIP, ranking precision fell and irrelevant frames
were common. Keep CLIP exploratory and use the default text-oriented path.
Temporal answer follow-ups now retain the requested modality, and exploratory
frame responses explicitly say a visual answer is unavailable.
