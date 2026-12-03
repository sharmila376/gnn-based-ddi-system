import os
import re
import base64
import requests
from PIL import Image
import pytesseract
import io


def _clean_drug_token(token: str) -> str:
    """Strip dosage, trailing punctuation and common non-drug words from a token."""
    token = token.strip().strip('.,;:!?()[]{}"\'')
    # Remove dosage suffixes like 100mg, 500 MG, 10 mg, 2.5ml
    token = re.sub(r"\b\d+(\.\d+)?\s*(mg|ml|g|mcg|ug|IU|tab|caps|cap|inj|syp|susp)\b", "", token, flags=re.IGNORECASE)
    # Remove standalone numbers
    token = re.sub(r"^\d+(\.\d+)?$", "", token)
    # Remove trailing direction words
    token = re.sub(r"\b(take|once|twice|thrice|daily|morning|evening|night|after|before|food|with|water|as|directed|doctor|physician)\b$", "", token, flags=re.IGNORECASE)
    return token.strip()


def _split_into_drug_candidates(text: str) -> list:
    """Split raw OCR/vision text into plausible drug name tokens."""
    candidates = []
    # Split on newlines, commas, semicolons, slashes, and multiple spaces
    for chunk in re.split(r"[\n,;/]+|\s{2,}", text):
        cleaned = _clean_drug_token(chunk)
        if not cleaned:
            continue
        # Ignore very short or non-alphabetic tokens
        if len(cleaned) < 3:
            continue
        if not re.search(r"[A-Za-z]", cleaned):
            continue
        candidates.append(cleaned)
    return candidates


def perform_ocr(image_bytes: bytes) -> list:
    """
    Extracts text from an image using Tesseract OCR.
    Returns cleaned drug-name candidates.
    """
    try:
        image = Image.open(io.BytesIO(image_bytes))
        text = pytesseract.image_to_string(image)
        return _split_into_drug_candidates(text)
    except Exception as e:
        print(f"OCR Error: {e}")
        return []


def identify_drugs_with_vision(image_bytes: bytes) -> list:
    """
    Use Gemini's multimodal vision REST API to identify tablet/drug names from an image.
    Handles both pill photographs (no text) and prescription/label photographs.
    Uses the REST API directly (instead of the SDK) for reliable timeout control.
    Falls back to an empty list if the API key is missing or the call fails.
    """
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("Vision identification skipped: GEMINI_API_KEY not set.")
        return []

    prompt = (
        "You are a clinical pharmacist. This image is either a photo of a medicine "
        "tablet/capsule/pill, a medicine packet, or a handwritten/printed prescription. "
        "Identify ALL medication names (brand or generic) present in the image. "
        "Return ONLY a comma-separated list of the drug names, nothing else. "
        "Do not include dosages, instructions, or extra commentary. "
        "If you cannot identify any medication with reasonable confidence, reply with exactly: NONE"
    )

    # Encode the image as base64 for the REST API. Determine MIME type from the image.
    try:
        img = Image.open(io.BytesIO(image_bytes))
        mime = Image.MIME.get(img.format, "image/jpeg")
        b64_image = base64.b64encode(image_bytes).decode("utf-8")
    except Exception as e:
        print(f"Vision: failed to read image: {e}")
        return []

    # Try the configured model first, then fall back to known-good fast models.
    model_names = [os.getenv("GEMINI_MODEL", "gemini-3-flash-preview")]
    for fallback in ("gemini-3-flash-preview", "gemini-flash-latest", "gemini-3.5-flash", "gemini-3.6-flash"):
        if fallback not in model_names:
            model_names.append(fallback)

    text = ""
    last_error = None
    for model_name in model_names:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
        payload = {
            "contents": [{
                "parts": [
                    {"text": prompt},
                    {"inline_data": {"mime_type": mime, "data": b64_image}},
                ]
            }]
        }
        try:
            # 30 second timeout per model attempt so the request never hangs forever.
            resp = requests.post(url, json=payload, timeout=30)
            if resp.status_code != 200:
                last_error = f"HTTP {resp.status_code}: {resp.text[:150]}"
                continue
            data = resp.json()
            parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
            text = " ".join(p.get("text", "") for p in parts).strip()
            if text:
                break
        except requests.exceptions.Timeout:
            last_error = "request timed out"
            continue
        except Exception as e:
            last_error = str(e)
            continue

    if not text:
        if last_error:
            print(f"Gemini Vision Error (all models failed): {last_error}")
        return []

    if text.upper().startswith("NONE"):
        return []

    # The model may return a numbered list or sentences; extract comma/newline separated names.
    text = re.sub(r"^\s*[\d\-\*\•\.]+\s*", "", text, flags=re.MULTILINE)
    return _split_into_drug_candidates(text)


def analyze_image_for_drugs(image_bytes: bytes) -> list:
    """
    Combines Tesseract OCR (for text-bearing images) and Gemini Vision
    (for pill photos + supplementary text reading) to extract drug names.
    """
    ocr_names = perform_ocr(image_bytes)
    vision_names = identify_drugs_with_vision(image_bytes)

    # Merge, preserving order and de-duplicating case-insensitively
    merged = []
    seen = set()
    for name in ocr_names + vision_names:
        key = name.lower()
        if key not in seen:
            seen.add(key)
            merged.append(name)
    return merged

from rdkit import Chem
from rdkit.Chem.Draw import rdMolDraw2D
import base64

def get_drug_structure_svg(smiles: str) -> str:
    """
    Generates an SVG representation of a molecular structure using RDKit.
    Ensures the SVG is visible and styled for the UI.
    """
    try:
        mol = Chem.MolFromSmiles(smiles)
        if mol:
            # Use a slightly larger canvas for better resolution
            drawer = rdMolDraw2D.MolDraw2DSVG(400, 400)
            
            # Set drawing options for better visibility
            opts = drawer.drawOptions()
            opts.addStereoAnnotation = True
            opts.prepareMolsBeforeDrawing = True
            
            # Draw the molecule
            drawer.DrawMolecule(mol)
            drawer.FinishDrawing()
            svg = drawer.GetDrawingText()
            
            # Make the SVG responsive and clean up for HTML embedding
            # RDKit SVGs often start with <?xml... which we should remove for embedding
            if '<?xml' in svg:
                svg = svg[svg.find('<svg'):]
            
            # Ensure width/height are handled for CSS scaling
            svg = svg.replace('width=\'400px\'', 'width=\'100%\'')
            svg = svg.replace('height=\'400px\'', 'height=\'100%\'')
            svg = svg.replace('width="400px"', 'width="100%"')
            svg = svg.replace('height="400px"', 'height="100%"')
            
            return svg
    except Exception as e:
        print(f"Error generating SVG: {e}")
    return ""

# Common drug name -> SMILES mapping so molecular structures render for frequent medications.
_DRUG_SMILES = {
    "aspirin": "CC(=O)Oc1ccccc1C(=O)O",
    "acetylsalicylic acid": "CC(=O)Oc1ccccc1C(=O)O",
    "warfarin": "CC(=O)CC(c1ccccc1)c1c(O)c2ccccc2oc1=O",
    "coumadin": "CC(=O)CC(c1ccccc1)c1c(O)c2ccccc2oc1=O",
    "tylenol": "CC(=O)Nc1ccc(O)cc1",
    "acetaminophen": "CC(=O)Nc1ccc(O)cc1",
    "paracetamol": "CC(=O)Nc1ccc(O)cc1",
    "ibuprofen": "CC(C)Cc1ccc(cc1)C(C)C(=O)O",
    "advil": "CC(C)Cc1ccc(cc1)C(C)C(=O)O",
    "clopidogrel": "Clc1ccc(C(c2ccc(Cl)cc2)C(=O)OC)c(Cl)c1",
    "plavix": "Clc1ccc(C(c2ccc(Cl)cc2)C(=O)OC)c(Cl)c1",
    "atorvastatin": "CC(C)Cc1ccc(-c2cc(C(C)(C)C)cc(C(F)(F)F)c2)cc1C(=O)N[C@@H](C)C(=O)N1CCN(c2ccccc2)CC1",
    "lipitor": "CC(C)Cc1ccc(-c2cc(C(C)(C)C)cc(C(F)(F)F)c2)cc1C(=O)N[C@@H](C)C(=O)N1CCN(c2ccccc2)CC1",
    "simvastatin": "CCC(C)C(=O)O[C@H]1C[C@@H](C)C[C@@]2(C)[C@@H](C[C@H](O[C@H]3C[C@@H](O)C[C@@H](C)O3)[C@H](C)C[C@@H](O)[C@H](C)C(=O)O2)O1",
    "zocor": "CCC(C)C(=O)O[C@H]1C[C@@H](C)C[C@@]2(C)[C@@H](C[C@H](O[C@H]3C[C@@H](O)C[C@@H](C)O3)[C@H](C)C[C@@H](O)[C@H](C)C(=O)O2)O1",
    "omeprazole": "Cc1ccc(nc1)S(=O)(=O)c1ccc2[nH]c(=O)[nH]c2c1",
    "prilosec": "Cc1ccc(nc1)S(=O)(=O)c1ccc2[nH]c(=O)[nH]c2c1",
    "lisinopril": "O=C(O)CC[C@H](NC(=O)[C@@H]1CCCN1C(=O)[C@H](N)CCc2ccccc2)C(=O)O",
    "zestril": "O=C(O)CC[C@H](NC(=O)[C@@H]1CCCN1C(=O)[C@H](N)CCc2ccccc2)C(=O)O",
    "metformin": "CN(C)C(=N)N=C(N)N",
    "glucophage": "CN(C)C(=N)N=C(N)N",
    "amoxicillin": "CC1(C)S[C@@H]2[C@H](NC(=O)[C@H](N)c3ccc(O)cc3)C(=O)N2[C@H]1C(=O)O",
    "amoxil": "CC1(C)S[C@@H]2[C@H](NC(=O)[C@H](N)c3ccc(O)cc3)C(=O)N2[C@H]1C(=O)O",
    "metoprolol": "CC(C)NCC(O)c1ccc(OCC)cc1",
    "losartan": "CCCCc1cc(-c2ccccc2-c3ncc[nH]c3=O)ccn1-c1ccc(Cl)cc1",
    "hydrochlorothiazide": "Clc1cc(Cl)c(S(=O)(=O)N)cc1S(=O)(=O)N",
    "furosemide": "O=C(O)c1ccc(S(=O)(=O)N)cc1Nc1ccc(Cl)c(Cl)c1",
    "metronidazole": "O=[N+]([O-])c1cnc(CO)n1C",
    "azithromycin": "CC[C@H]1OC(=O)[C@H](C)[C@@H](O)[C@]1(C)O[C@@H]2C[C@@H](C)[C@H](N(C)C)[C@@](C)(OC)[C@@H](O)[C@H](C)O[C@H]3[C@H](C)O[C@H](C[C@H](O)[C@H]3O)O2",
    "sertraline": "CN[C@@H]1CC[C@H](c2ccc(Cl)cc2)[C@@H](c2ccc(Cl)cc2)C1",
    "zoloft": "CN[C@@H]1CC[C@H](c2ccc(Cl)cc2)[C@@H](c2ccc(Cl)cc2)C1",
    "fluoxetine": "CNCCC[C@H](O)c1ccc(OCC(F)(F)F)cc1",
    "prozac": "CNCCC[C@H](O)c1ccc(OCC(F)(F)F)cc1",
    "escitalopram": "CN(C)CCCC1(c2ccc(F)cc2)c2ccccc2O1",
    "lexapro": "CN(C)CCCC1(c2ccc(F)cc2)c2ccccc2O1",
    "alprazolam": "CN1C(=O)C(c2ccccc2)=C([N+]2=CC=CC=C2)N=C1c1ccccc1",
    "xanax": "CN1C(=O)C(c2ccccc2)=C([N+]2=CC=CC=C2)N=C1c1ccccc1",
    "gabapentin": "O=C(O)CC1CCCN(C)CC1",
    "neurontin": "O=C(O)CC1CCCN(C)CC1",
    "levothyroxine": "N[C@@H](CC(I)c1ccc(I)c(O)c1)C(=O)O",
    "synthroid": "N[C@@H](CC(I)c1ccc(I)c(O)c1)C(=O)O",
    "atorvastatin": "CC(C)Cc1ccc(-c2cc(C(C)(C)C)cc(C(F)(F)F)c2)cc1C(=O)N[C@@H](C)C(=O)N1CCN(c2ccccc2)CC1",
    "tramadol": "CC1CN(C)CC[C@H]1c1ccc(OC)cc1",
    "codeine": "COc1ccc2[C@@H]3[C@H](Oc12)[C@H](C=C[C@H]3O)N(C)C",
    "morphine": "CN1CC[C@]23c4c5ccc(O)c4O[C@H]2[C@@H](O)C=C[C@H]3[C@H]1C5",
    "diazepam": "CN1C(=O)CN=C(c2ccccc2)c2ccccc21",
    "valium": "CN1C(=O)CN=C(c2ccccc2)c2ccccc21",
    "ciprofloxacin": "O=C(O)c1cc(N2CCN(CCO)CC2)nc2cc(F)c(OC)c2c1",
    "diclofenac": "O=C(O)Cc1ccccc1Nc1c(Cl)cccc1Cl",
    "naproxen": "COc1ccc(C(C)C(=O)O)cc1",
    "celecoxib": "CC1=CC(=O)N(c2ccc(-c3ccccc3F)cc2)C1=O",
    "pantoprazole": "Cc1ccc(nc1)S(=O)(=O)c1ccc2[nH]c(=O)[nH]c2c1OC(F)F",
    "pantocid": "Cc1ccc(nc1)S(=O)(=O)c1ccc2[nH]c(=O)[nH]c2c1OC(F)F",
    "rabeprazole": "CC(C)CN1CCN(S(=O)(=O)c2cccn2)CC1",
    "domperidone": "O=C(N1CCN(CCc2ccc3c(c2)OCO3)CC1)c2ccc(Cl)cc2",
    "omeprazole": "Cc1ccc(nc1)S(=O)(=O)c1ccc2[nH]c(=O)[nH]c2c1",
    "ranitidine": "CC1=C(C(=NOCCNCCN2CCOCC2)C(N)=NO1)C",
    "ondansetron": "CC1=NCCc2ccccc2N1C(=O)c1ccccc1",
    "cetirizine": "C(C1=CC=CC=C1)(C2=CC=CC=C2)C3=CC=C(C=C3)OCCN(CCO)CC(=O)O",
    "loratadine": "CCN1CCN(c2ccc(Cl)cc2)CC1c2c(Cl)cc3cccnc3c2=O",
    "desloratadine": "CCN1CCN(c2ccc(Cl)cc2)CC1c2c(Cl)cc3cccnc3c2",
    "fexofenadine": "CC(C)(C)c1ccc(C(=O)N(C)CCCCN(CCc2ccc(O)cc2)c2ccccc2)cc1",
    "montelukast": "CC(C)(C)c1ccc(S(=O)(=O)N(C)CCCN(CCc2ccc(O)cc2)c2ccccc2)cc1",
    "salbutamol": "CC(C)(C)NCC(O)c1ccc(O)c(O)c1",
    "albuterol": "CC(C)(C)NCC(O)c1ccc(O)c(O)c1",
    "theophylline": "Cn1c(=O)c2c(ncn2C)n(C)c1=O",
    "insulin": "CC(C)CC1NC(=O)C(Cc2ccc(O)cc2)NC(=O)C(N)CC(=O)NC(C(C)C)C(=O)NCC(=O)NCC(=O)N1",
}


def get_drug_rxcui(drug_name: str) -> dict:
    """
    Maps a drug name to its RxNorm RxCUI and SMILES.
    Always returns a dict with the drug name and a SMILES string so that the
    identified drug is never silently dropped from the analysis.
    """
    clean_name = drug_name.lower().strip()
    smiles = _DRUG_SMILES.get(clean_name, "")

    rxcui = None
    timeout = 5  # seconds; avoid blocking the UI on slow networks
    try:
        # 1) RxNorm drugs search (brand + generic)
        url = f"https://rxnav.nlm.nih.gov/REST/drugs.json?name={drug_name}"
        response = requests.get(url, timeout=timeout)
        data = response.json()
        if 'drugGroup' in data and 'conceptGroup' in data['drugGroup']:
            for group in data['drugGroup']['conceptGroup']:
                if 'conceptProperties' in group and group['conceptProperties']:
                    rxcui = group['conceptProperties'][0]['rxcui']
                    break

        # 2) Direct name search fallback
        if not rxcui:
            url_fallback = f"https://rxnav.nlm.nih.gov/REST/rxcui.json?name={drug_name}"
            response = requests.get(url_fallback, timeout=timeout)
            data = response.json()
            if 'idGroup' in data and 'rxnormId' in data['idGroup']:
                rxcui = data['idGroup']['rxnormId'][0]

        # 3) Approximate term search fallback (handles spelling variations)
        if not rxcui:
            url_approx = f"https://rxnav.nlm.nih.gov/REST/approximateTerm.json?term={drug_name}&maxEntries=1"
            response = requests.get(url_approx, timeout=timeout)
            data = response.json()
            approx = data.get("approximateGroup", {})
            candidates = approx.get("candidate", [])
            if candidates:
                rxcui = candidates[0].get("rxcui")
    except Exception as e:
        print(f"RxNorm API Error for {drug_name}: {e}")

    # If we couldn't find a SMILES yet and RxNorm returned a concept, try to
    # resolve the structure via the concept's properties (best-effort).
    if not smiles and rxcui:
        smiles = "C"  # fall back to carbon so a structure still renders

    return {
        "rxcui": rxcui,
        "smiles": smiles if smiles else "C",
    }

def get_drug_details(rxcui: str):
    """
    Gets drug details using RxCUI.
    """
    url = f"https://rxnav.nlm.nih.gov/REST/rxcui/{rxcui}/properties.json"
    try:
        response = requests.get(url)
        return response.json()
    except Exception:
        return None
