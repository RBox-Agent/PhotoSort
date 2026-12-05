"""Optional vision backends. Imports heavy AI packages only when a scan starts."""
from __future__ import annotations
import base64
import io
import json
import urllib.request
from pathlib import Path
from functools import lru_cache

MODEL_NAME = 'ViT-B-32'
MODEL_WEIGHTS = 'laion2b_s34b_b79k'
OLLAMA_MODEL = 'gemma3:4b'
OLLAMA_URL = 'http://127.0.0.1:11434/api/generate'


@lru_cache(maxsize=1)
def openclip():
    import open_clip
    import torch
    model, _, preprocess = open_clip.create_model_and_transforms(
        MODEL_NAME, pretrained=MODEL_WEIGHTS, device='cpu')
    model.eval()
    tokenizer = open_clip.get_tokenizer(MODEL_NAME)
    return torch, model, preprocess, tokenizer


class OpenCLIPClassifier:
    def __init__(self):
        self.torch, self.model, self.preprocess, self.tokenizer = openclip()
        self._cached_categories = None
        self._cached_vectors = None

    def _text_vectors(self, categories):
        key = tuple(categories)
        if self._cached_categories != key:
            prompts = [f'a photograph, illustration or artwork featuring {name.lower()}' for name in categories]
            with self.torch.no_grad():
                features = self.model.encode_text(self.tokenizer(prompts))
                features = features / features.norm(dim=-1, keepdim=True)
            self._cached_categories = key
            self._cached_vectors = features
        return self._cached_vectors

    def __call__(self, picture: Path, categories: list[str]):
        from PIL import Image, ImageOps
        with Image.open(picture) as img:
            image = ImageOps.exif_transpose(img).convert('RGB')
            tensor = self.preprocess(image).unsqueeze(0)
        with self.torch.no_grad():
            features = self.model.encode_image(tensor)
            features = features / features.norm(dim=-1, keepdim=True)
            similarity = (features @ self._text_vectors(categories).T)[0]
        return sorted(zip(categories, similarity.tolist()), key=lambda pair: pair[1], reverse=True)


def discover_subjects(picture: Path) -> list[str]:
    """Ask the local Ollama server for short categories; keep no remote/cloud URLs."""
    from PIL import Image, ImageOps
    with Image.open(picture) as im:
        im = ImageOps.exif_transpose(im).convert('RGB')
        im.thumbnail((768, 768))
        mem = io.BytesIO()
        im.save(mem, format='JPEG', quality=82)
    encoded = base64.b64encode(mem.getvalue()).decode('ascii')
    question = (
        'Describe the PRIMARY visible subjects of the image for organizing an image collection. '
        'Reply with ONLY a JSON object with a subjects array of 1 to 4 short, useful, '
        'general folder/category names (examples: Cars, Women, Planets, Dragons, Cyberpunk Cities). '
        'Avoid subjective or sensitive inferences about identity. Avoid vague categories like Images or Art. '
        'Do not output filenames, identifying details, or any other keys.'
    )
    payload = {'model': OLLAMA_MODEL, 'prompt': question, 'images': [encoded],
               'stream': False, 'format': 'json', 'options': {'temperature': 0}}
    data = json.dumps(payload).encode('utf-8')
    request = urllib.request.Request(OLLAMA_URL, data=data,
                                     headers={'Content-Type': 'application/json'}, method='POST')
    try:
        with urllib.request.urlopen(request, timeout=240) as response:
            output = json.load(response)
    except Exception as exc:
        raise RuntimeError('Ollama vision request failed. Check Ollama is running and '
                           f'{OLLAMA_MODEL} is installed: {exc}') from exc
    try:
        parsed = json.loads(output.get('response', '{}'))
    except json.JSONDecodeError as exc:
        raise RuntimeError('Ollama returned invalid JSON for ' + picture.name) from exc
    values = parsed.get('subjects', [])
    return [value for value in values if isinstance(value, str)][:4]
