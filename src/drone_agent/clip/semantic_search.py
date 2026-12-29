def rank_text_similarity(image_embedding, text_embeddings, labels):
    """Return cosine similarities for normalized CLIP embeddings."""
    import numpy as np
    image=np.asarray(image_embedding,dtype=float)
    matrix=np.asarray(text_embeddings,dtype=float)
    scores=matrix @ image
    return sorted([{"text":labels[i],"similarity":float(scores[i])} for i in range(len(labels))],
                  key=lambda x:x["similarity"],reverse=True)
