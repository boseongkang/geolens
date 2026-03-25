"""Scene analysis service — BLIP-2 image captioning + classification.

Phase 1: Uses a lightweight local model or API fallback.
Phase 2: Full BLIP-2 / CLIP integration for richer analysis.
"""

import io
import logging

from app.schemas.photo import SceneAnalysis

logger = logging.getLogger(__name__)

# Category mapping from scene keywords
CATEGORY_KEYWORDS = {
    "landscape": ["mountain", "ocean", "lake", "forest", "valley", "sunset",
                   "sunrise", "sky", "field", "river", "waterfall", "desert"],
    "portrait": ["person", "man", "woman", "people", "face", "smile",
                 "couple", "group", "child"],
    "street": ["street", "road", "car", "traffic", "sidewalk", "market",
               "shop", "sign", "pedestrian", "bicycle"],
    "architecture": ["building", "church", "temple", "tower", "bridge",
                     "castle", "cathedral", "mosque", "palace", "ruins"],
    "food": ["food", "dish", "restaurant", "meal", "plate", "coffee",
             "drink", "table", "kitchen"],
    "wildlife": ["animal", "bird", "cat", "dog", "fish", "horse",
                 "elephant", "deer", "butterfly", "whale"],
}


async def analyze_scene(image_bytes: bytes) -> SceneAnalysis:
    """Analyze image content and return caption, tags, and category.

    Current implementation uses BLIP-2 via transformers library.
    Falls back to basic analysis if model isn't loaded.
    """
    try:
        return await _analyze_with_blip2(image_bytes)
    except Exception as e:
        logger.warning(f"BLIP-2 analysis failed, using fallback: {e}")
        return SceneAnalysis(
            caption="Photo uploaded — AI analysis pending",
            tags=[],
            category="uncategorized",
        )


async def _analyze_with_blip2(image_bytes: bytes) -> SceneAnalysis:
    """Run BLIP-2 captioning model on the image.

    Requires: pip install transformers torch Pillow
    Model: Salesforce/blip2-opt-2.7b (runs on GPU, ~5GB VRAM)
    For Mac M2: use device="mps" with float16
    """
    from PIL import Image
    from transformers import Blip2Processor, Blip2ForConditionalGeneration
    import torch

    # Detect best available device
    if torch.cuda.is_available():
        device = "cuda"
        dtype = torch.float16
    elif torch.backends.mps.is_available():
        device = "mps"
        dtype = torch.float16
    else:
        device = "cpu"
        dtype = torch.float32

    model_id = "Salesforce/blip2-opt-2.7b"

    # Load model (cached after first call)
    processor = Blip2Processor.from_pretrained(model_id)
    model = Blip2ForConditionalGeneration.from_pretrained(
        model_id, torch_dtype=dtype
    ).to(device)

    image = Image.open(io.BytesIO(image_bytes)).convert("RGB")

    # Generate caption
    inputs = processor(images=image, return_tensors="pt").to(device, dtype)
    generated_ids = model.generate(**inputs, max_new_tokens=50)
    caption = processor.batch_decode(generated_ids, skip_special_tokens=True)[0].strip()

    # Extract tags from caption
    caption_lower = caption.lower()
    tags = []
    all_keywords = []
    for cat_keywords in CATEGORY_KEYWORDS.values():
        all_keywords.extend(cat_keywords)
    for keyword in all_keywords:
        if keyword in caption_lower:
            tags.append(keyword)

    # Determine category
    category = _classify_category(caption_lower, tags)

    # Generate more tags via visual question answering
    extra_tags = await _vqa_tags(processor, model, image, device, dtype)
    tags = list(set(tags + extra_tags))

    return SceneAnalysis(caption=caption, tags=tags, category=category)


async def _vqa_tags(processor, model, image, device, dtype) -> list[str]:
    """Use BLIP-2 VQA to extract additional scene tags."""
    questions = [
        "What time of day is it in this photo?",
        "What is the weather like?",
        "What colors are prominent?",
    ]
    tags = []
    for q in questions:
        try:
            inputs = processor(images=image, text=q, return_tensors="pt").to(
                device, dtype
            )
            out = model.generate(**inputs, max_new_tokens=20)
            answer = processor.batch_decode(out, skip_special_tokens=True)[0].strip()
            if answer and len(answer) < 30:
                tags.append(answer.lower())
        except Exception:
            continue
    return tags


def _classify_category(caption: str, tags: list[str]) -> str:
    """Classify photo into a category based on caption and tags."""
    scores = {cat: 0 for cat in CATEGORY_KEYWORDS}
    combined = caption + " " + " ".join(tags)

    for category, keywords in CATEGORY_KEYWORDS.items():
        for kw in keywords:
            if kw in combined:
                scores[category] += 1

    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "uncategorized"
