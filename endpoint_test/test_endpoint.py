"""Quick check that the Azure OpenAI deployment can do what the MedXpertQA-MM task needs.

Required env vars: AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY, AZURE_OPENAI_DEPLOYMENT,
AZURE_OPENAI_API_VERSION. The key is never given a default here.
"""
import base64
import os
import struct
import zlib

from openai import AzureOpenAI

DEPLOYMENT = os.environ["AZURE_OPENAI_DEPLOYMENT"]
client = AzureOpenAI(
    azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
    api_key=os.environ["AZURE_OPENAI_API_KEY"],
    api_version=os.environ["AZURE_OPENAI_API_VERSION"],
)


def solid_png_data_url(rgb, size=64):
    """Build a tiny solid-color PNG with only the standard library."""
    row = b"\x00" + bytes(rgb) * size
    raw = zlib.compress(row * size)

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", raw)
        + chunk(b"IEND", b"")
    )
    return "data:image/png;base64," + base64.b64encode(png).decode()


RED = solid_png_data_url((255, 0, 0))
BLUE = solid_png_data_url((0, 0, 255))


def image_part(url):
    return {"type": "image_url", "image_url": {"url": url}}


checks = {
    "1. text only": dict(
        messages=[{"role": "user", "content": "Reply with the single word: ready"}],
    ),
    "2. one image": dict(
        messages=[{"role": "user", "content": [
            {"type": "text", "text": "What single color is this image? One word."},
            image_part(RED),
        ]}],
    ),
    "3. two images": dict(
        messages=[{"role": "user", "content": [
            {"type": "text", "text": "Name the color of image 1 and image 2, in order, comma separated."},
            image_part(RED),
            image_part(BLUE),
        ]}],
    ),
    "4. JSON output": dict(
        messages=[{"role": "user", "content": 'Return JSON like {"answer": "A", "cited_pmids": []} for: is 2+2=4? A=yes B=no'}],
        response_format={"type": "json_object"},
    ),
    "5. temperature=0": dict(
        messages=[{"role": "user", "content": "Reply with the single word: ready"}],
        temperature=0,
    ),
    "6. seed=42": dict(
        messages=[{"role": "user", "content": "Reply with the single word: ready"}],
        seed=42,
    ),
}

for effort in ["low", "medium", "high"]:
    checks[f"7. reasoning_effort={effort}"] = dict(
        messages=[{"role": "user", "content": "What is 17 * 23 + 41? Reply with just the number."}],
        reasoning_effort=effort,
    )

for name, kwargs in checks.items():
    print(f"\n== {name}")
    try:
        r = client.chat.completions.create(model=DEPLOYMENT, max_completion_tokens=2000, **kwargs)
        print("model reported:", r.model)
        print("reply:", r.choices[0].message.content)
        print("finish_reason:", r.choices[0].finish_reason)
        print("usage:", r.usage)
    except Exception as e:
        print("ERROR:", type(e).__name__, e)
