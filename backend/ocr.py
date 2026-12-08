import re
import cv2
import pytesseract

#THIS takes and standardizes hte pics by making them same width or height and grayscaling.
def preprocess(img):
    if img is None:
        raise FileNotFoundError(f"Could not read image: {img}")

    h, w = img.shape[:2]
    if max(h, w) < 1500:
        scale = 1500 / max(h, w)
        img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC) #Utilized CV2 library as reference

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) #Utilized CV2 library as reference
    gray = cv2.bilateralFilter(gray, 9, 75, 75)  #Utilized CV2 library as reference
    return gray

    

#This uses Tesseract OCR (a program which can extract text from images) and cleans out the return
def run_ocr(images):
    lines = []
    for img in images:
        for psm in (3, 6, 11, 12, 13):
            text = pytesseract.image_to_string(
                img,
                config=f"--oem 3 --psm {psm}"
            )

            for line in text.splitlines():
                clean = line.strip()
                if clean and clean not in lines:
                    lines.append(clean)
    return "\n".join(lines)

#This function takes all the inputs from the OCR, and takes out values with key words from it
def extract_fields(text):
    fields = {}

    m = re.search(r"(?<!\d)(\d[ -]?){12,18}\d(?!\d)", text) # Utilized Claude to develop a searcher from credit card number
    if m:
        fields["card_number"] = re.sub(r"[ -]", "", m.group(0))

    m = re.search(
        r"(?:PIN|SECURITY\s*CODE|ACCESS\s*(?:CODE|NUMBER)|CVV)\W{0,3}([A-Z0-9]{3,10})", # Utilzied Claude to find CVV
        text,
        re.IGNORECASE,
    )
    if m:
        fields["pin"] = m.group(1)

    m = re.search(
        r"(?:BALANCE|VALUE|AMOUNT|LOAD(?:ED)?)\W{0,3}\$?\s?(\d{1,4}(?:[.,]\d{2})?)", # Utilized Claude to get value
        text,
        re.IGNORECASE,
    )
    if not m:
        m = re.search(r"\$\s?(\d{1,4}(?:[.,]\d{2})?)", text) # Utilized Claude to get amount
    if m:
        fields["amount"] = m.group(1).replace(",", ".")

    m = re.search(
        r"(?:EXP(?:IRES|IRATION)?|VALID\s*THRU)\W{0,3}(\d{1,2}\s?[/-]\s?\d{2,4})", # Utilized Claude to get expiration number
        text,
        re.IGNORECASE,
    )
    if m:
        fields["expiration"] = m.group(1).replace(" ", "")

    urls = re.findall(r"(?:https?://|www\.)\S+|\b[\w-]+\.(?:com|net|org)\S*", text, re.I) # Used Claude to get Phone number and URLs
    if urls:
        fields["urls"] = sorted(set(urls))
    phones = re.findall(r"\b1?[-. ]?\(?\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b", text)
    if phones:
        fields["phones"] = sorted(set(p.strip() for p in phones))

    return fields

# Modern credit card utilzie a Luhn algorithm to generate credit card numbers.
# SOURCED: https://stripe.com/resources/more/how-to-use-the-luhn-algorithm-a-guide-in-applications-for-businesses
# This is a validation function that checks if a set of numbers pass the Luhn validation
def luhn_val(number):
    total, alt = 0, False
    for ch in reversed(number):
        d = int(ch)
        if alt:
            d *= 2
            if d > 9:
                d -= 9
        total += d
        alt = not alt
    return total % 10 == 0

# This function masks all but the last 4 digits of the user's acct to ensure security (like modern sites). 
# This is important for commercial products.
def mask(value, keep = 4):
    return "*" * max(len(value) - keep, 0) + value[-keep:]

#AI was minimally used and cited within this document.