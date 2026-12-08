"""Unipay algorithm - digitized transations.
Developed by Aryan Tuteja.
Presented for CSCI 128 led by Mr. Tanmay Desai.
Optimized with artificial intelligence including OpenAI's ChatGPT and Anthropic's Claude (NOTED where such tools were used).
Utilized open-sources libraries.
Governed by MIT LICENSE @2026

FINAL PROJECT
"""
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import numpy as np
import cv2  #ORC utilized for image->text conversion.
import base64

#NOTE: This is a local file, to install, use installer from Tesseract OCR found on Github
#SOURCE: https://github.com/UB-Mannheim/tesseract/wiki


from backend.ocr import (
    preprocess,
    run_ocr,
    extract_fields,
    luhn_val,
    mask
)

app = FastAPI(title="Unipay OCR API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://uni-pay-eight.vercel.app"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {"message": "Unipay OCR API is running!"}


@app.post("/scan")
async def scan_gift_card(file: UploadFile = File(...)):

    # Check uploaded file type.
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(
            status_code=400,
            detail="Please upload an image."
        )

    # Read uploaded image without saving it.
    contents = await file.read(8 * 1024 * 1024 + 1)

    if len(contents) > 8 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="Image must be smaller than 8 MB."
        )

    # Convert image bytes into an OpenCV image.
    image_array = np.frombuffer(contents, np.uint8)
    img = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

    if img is None:
        raise HTTPException(
            status_code=400,
            detail="Could not process uploaded image."
        )

    # IMAGE PREPROCESSING
    processed = preprocess(img)

    # OCR
    raw_text = run_ocr([processed])

    # FIELD EXTRACTION
    fields = extract_fields(raw_text)

    # VALIDATION AND MASKING
    if "card_number" in fields:
        fields["card_number_luhn_val"] = luhn_val(
            fields["card_number"]
        )

        fields["card_number"] = mask(fields["card_number"])

    if "pin" in fields:
        fields["pin"] = "[REDACTED]"

    # Return extracted information.
    ok, buf = cv2.imencode(".jpg", processed, [cv2.IMWRITE_JPEG_QUALITY, 80])
    processed_b64 = (
        "data:image/jpeg;base64," + base64.b64encode(buf).decode("utf-8")
        if ok else None
    )

    return {
        "fields": fields,
        "raw_text": raw_text,
        "processed_image": processed_b64,
    }
