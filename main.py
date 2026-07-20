"""
Background Remover - Backend Server
------------------------------------
এই সার্ভারটা ছবি নেয়, rembg (ওপেন-সোর্স AI মডেল) দিয়ে ব্যাকগ্রাউন্ড রিমুভ করে,
আর ট্রান্সপারেন্ট PNG ফেরত পাঠায়।

চালানোর নিয়ম (README.md দেখো বিস্তারিত জানার জন্য):
    pip install -r requirements.txt
    uvicorn main:app --host 0.0.0.0 --port 8000
"""

import io
import time

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from rembg import remove, new_session
from PIL import Image

app = FastAPI(title="BG Remover API", version="1.0.0")

# ---------------------------------------------------------------------------
# CORS: Chrome Extension থেকে রিকোয়েস্ট আসতে দেওয়ার জন্য এটা জরুরি।
# প্রোডাকশনে গেলে allow_origins-এ শুধু নিজের extension id বসানো ভালো,
# কিন্তু ডেভেলপমেন্টে "*" রাখা সবচেয়ে ঝামেলাহীন।
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

import os

# rembg সেশন একবার লোড করে রাখছি (প্রতি রিকোয়েস্টে মডেল রিলোড করলে স্লো হয়ে যাবে)
# ডিফল্ট মডেল "u2net" - ভালো কোয়ালিটি কিন্তু বেশি RAM লাগে (~500MB+)।
# কম RAM-এর ফ্রি সার্ভারে (যেমন Render 512MB) চালাতে হলে MODEL_NAME=u2netp
# environment variable সেট করো - এটা ছোট, দ্রুত, কম RAM লাগে (কোয়ালিটি একটু কম)।
MODEL_NAME = os.environ.get("MODEL_NAME", "u2net")
SESSION = new_session(MODEL_NAME)

MAX_FILE_SIZE_MB = 12
ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp"}


@app.get("/")
def health_check():
    """সার্ভার লাইভ আছে কিনা চেক করার জন্য একটা সিম্পল এন্ডপয়েন্ট"""
    return {"status": "ok", "message": "BG Remover API চালু আছে"}


@app.post("/remove-bg")
async def remove_background(file: UploadFile = File(...)):
    """
    একটা ছবি নেয়, ব্যাকগ্রাউন্ড রিমুভ করে, PNG (transparent) রিটার্ন করে।
    """
    # --- ভ্যালিডেশন ---
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=400,
            detail="শুধু JPG, PNG বা WebP ছবি সাপোর্টেড।",
        )

    contents = await file.read()

    size_mb = len(contents) / (1024 * 1024)
    if size_mb > MAX_FILE_SIZE_MB:
        raise HTTPException(
            status_code=400,
            detail=f"ছবির সাইজ {MAX_FILE_SIZE_MB}MB-এর বেশি হতে পারবে না।",
        )

    try:
        start = time.time()

        # ইনপুট ছবি খোলা এবং ভ্যালিড ইমেজ কিনা যাচাই করা
        input_image = Image.open(io.BytesIO(contents))
        input_image.verify()  # করাপ্টেড ফাইল হলে এখানেই এরর দেবে

        # verify() করার পর ফাইল পয়েন্টার আবার খুলতে হয়
        input_image = Image.open(io.BytesIO(contents))

        # --- মূল কাজ: ব্যাকগ্রাউন্ড রিমুভ ---
        output_image = remove(input_image, session=SESSION)

        # আউটপুট PNG বাইটে কনভার্ট করা (transparent background রাখতে PNG লাগবে)
        output_buffer = io.BytesIO()
        output_image.save(output_buffer, format="PNG")
        output_bytes = output_buffer.getvalue()

        elapsed = round(time.time() - start, 2)

        return Response(
            content=output_bytes,
            media_type="image/png",
            headers={
                "X-Processing-Time": str(elapsed),
                "Access-Control-Expose-Headers": "X-Processing-Time",
            },
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"ছবি প্রসেস করতে সমস্যা হয়েছে: {str(e)}",
        )


if __name__ == "__main__":
    import os
    import uvicorn

    # Hugging Face Spaces ডিফল্টভাবে PORT env variable দিয়ে পোর্ট বলে দেয় (সাধারণত 7860)
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
