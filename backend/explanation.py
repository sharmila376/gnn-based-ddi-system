import os
import re

SEVERITY_ADVICE = {
    "High": "CRITICAL RISK: These drugs should likely not be taken together. This combination may lead to severe adverse effects.",
    "Moderate": "CAUTION REQUIRED: Potential for side effects. Dosage adjustment or close monitoring by a doctor is recommended.",
    "Low": "MONITOR: Minor interaction possible. Watch for unusual symptoms.",
}


def generate_clinical_explanation(drugs, interactions, patient_data):
    age = patient_data.get('age', 0)
    conditions = patient_data.get('conditions', '') or ''
    diseases = patient_data.get('diseases', '') or ''

    parts = ["### Clinical Analysis Report\n"]
    parts.append(f"**Patient Profile:** Age {age}, History of {diseases if diseases else 'no specific diseases noted'}.\n")

    if not interactions:
        parts.append("✅ **Result:** No known harmful interactions were detected between the medications provided for this patient profile.")
        return "\n".join(parts)

    parts.append("⚠️ **Interaction Warnings Found:**\n")

    for inter in interactions:
        drug_a = inter.get('drug_a', 'Drug A')
        drug_b = inter.get('drug_b', 'Drug B')
        severity = inter.get('severity', 'Moderate')
        inter_type = inter.get('type', 'Pharmacological interaction')
        prob = inter.get('probability', None)

        detail = f"**{drug_a} + {drug_b}** ({severity} Severity"
        if prob is not None:
            detail += f", {float(prob)*100:.1f}% confidence"
        detail += ")\n"
        detail += f"- *Mechanism:* {inter_type}\n"
        detail += f"- *Clinical Advice:* {SEVERITY_ADVICE.get(severity, 'Consult a physician.')}\n"

        if isinstance(age, (int, float)) and age > 65:
            detail += "- *Age Note:* Older adults are more sensitive to this combination due to reduced metabolic clearance.\n"
        if "liver" in conditions.lower() or "kidney" in conditions.lower():
            detail += "- *Condition Note:* Pre-existing organ impairment may increase drug toxicity levels.\n"

        parts.append(detail)

    parts.append("\n**Disclaimer:** This is an AI-generated clinical support tool. Always verify these results with a licensed medical professional before changing your medication regimen.")
    return "\n".join(parts)


def generate_llm_explanation(drugs, interactions, patient_data, api_key=None):
    if not api_key:
        api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return generate_clinical_explanation(drugs, interactions, patient_data)
    try:
        inter_text = "\n".join(
            f"- {i['drug_a']} + {i['drug_b']}: {i.get('severity','Moderate')} ({i.get('type','interaction')})"
            for i in interactions
        )
        prompt = (
            f"You are a clinical pharmacist. A patient (age {patient_data.get('age')}, "
            f"conditions: {patient_data.get('conditions') or 'none'}, "
            f"diseases: {patient_data.get('diseases') or 'none'}) is taking: {', '.join(drugs)}.\n"
            f"Detected interactions:\n{inter_text}\n"
            f"Provide a clear, patient-friendly clinical explanation (max 5 bullet points) "
            f"with advice and a disclaimer. Use markdown."
        )

        # Use the REST API directly for reliable timeout control (SDK timeouts don't work).
        import requests
        model_name = os.getenv("GEMINI_MODEL", "gemini-3-flash-preview")
        fallback_models = ("gemini-3-flash-preview", "gemini-flash-latest", "gemini-3.5-flash", "gemini-3.6-flash")
        model_names = [model_name] + [m for m in fallback_models if m != model_name]

        text = ""
        for name in model_names:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{name}:generateContent?key={api_key}"
            payload = {"contents": [{"parts": [{"text": prompt}]}]}
            try:
                resp = requests.post(url, json=payload, timeout=30)
                if resp.status_code != 200:
                    continue
                data = resp.json()
                parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
                text = " ".join(p.get("text", "") for p in parts).strip()
                if text:
                    break
            except Exception:
                continue

        return text if text.strip() else generate_clinical_explanation(drugs, interactions, patient_data)
    except Exception as e:
        print(f"LLM explanation failed, falling back: {e}")
        return generate_clinical_explanation(drugs, interactions, patient_data)
