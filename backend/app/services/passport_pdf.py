"""Server-side Unicode PDF generator for Personal Allergy Passport (en / mr / hi)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fpdf import FPDF

_FONT_CANDIDATES = [
    (Path("C:/Windows/Fonts/Nirmala.ttf"), Path("C:/Windows/Fonts/NirmalaB.ttf")),
    (Path("/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf"), Path("/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf")),
    (Path("/usr/share/fonts/truetype/lohit-devanagari/Lohit-Devanagari.ttf"), Path("/usr/share/fonts/truetype/lohit-devanagari/Lohit-Devanagari.ttf")),
    (Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"), Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")),
]

_LABELS = {
    "en": {
        "kicker": "ALLERGYGUARD · PERSONAL COMMUNICATION CARD",
        "title": "Food Allergy Passport",
        "lang": "Language: English",
        "holder": "Cardholder",
        "allergies": "Saved Food Allergies",
        "none": "No allergies currently saved.",
        "instructions": "Instructions for Kitchen & Staff",
        "default_notes": "Please check all ingredients, sauces, oils, and garnishes. Use clean utensils and surfaces.",
        "cross_contact": "Cross-Contact Precautions",
        "cross_body": "Even tiny traces from shared fryers, grills, cutting boards, or spoons can cause a reaction.",
        "aliases": "Other Common Ingredient Names",
        "emergency": "Emergency Contact",
        "disclaimer": "Safety Note: This card shares declared allergies. It does not guarantee food is safe. Always confirm ingredients and cross-contact with staff before eating.",
    },
    "mr": {
        "kicker": "ALLERGYGUARD · वैयक्तिक संवाद कार्ड",
        "title": "अन्न अॅलर्जी पासपोर्ट",
        "lang": "भाषा: मराठी (Marathi)",
        "holder": "कार्डधारक",
        "allergies": "नोंदवलेल्या अन्न अॅलर्जी",
        "none": "कोणतीही अॅलर्जी नोंदवलेली नाही.",
        "instructions": "स्वयंपाकघर व कर्मचाऱ्यांसाठी सूचना",
        "default_notes": "कृपया सर्व घटक, मसाले आणि तेल तपासा. स्वच्छ भांडी आणि साधने वापरा.",
        "cross_contact": "क्रॉस-कॉन्टॅक्ट खबरदारी",
        "cross_body": "सामायिक कढई, तवा किंवा चमच्यांमधून सूक्ष्म अंश आल्यासही त्रास होऊ शकतो.",
        "aliases": "इतर सामान्य नावे",
        "emergency": "आपत्कालीन संपर्क",
        "disclaimer": "सुरक्षा सूचना: हे कार्ड घोषित अॅलर्जी दर्शवते; अन्न सुरक्षिततेची हमी देत नाही. खाण्यापूर्वी कर्मचाऱ्यांशी खात्री करा.",
    },
    "hi": {
        "kicker": "ALLERGYGUARD · व्यक्तिगत संवाद कार्ड",
        "title": "खाद्य एलर्जी पासपोर्ट",
        "lang": "भाषा: हिन्दी (Hindi)",
        "holder": "कार्डधारक",
        "allergies": "दर्ज खाद्य एलर्जी",
        "none": "कोई एलर्जी दर्ज नहीं है।",
        "instructions": "रसोई और स्टाफ के लिए निर्देश",
        "default_notes": "कृपया सभी सामग्री, मसाले और तेल जांचें। साफ बर्तन और अलग सतह का उपयोग करें।",
        "cross_contact": "क्रॉस-कॉन्टैक्ट सावधानियां",
        "cross_body": "साझा फ्रायर, तवा या चम्मच से आने वाले सूक्ष्म अंश भी एलर्जी पैदा कर सकते हैं।",
        "aliases": "अन्य सामान्य नाम",
        "emergency": "आपातकालीन संपर्क",
        "disclaimer": "सुरक्षा सूचना: यह कार्ड घोषित एलर्जी बताता है, सुरक्षा की गारंटी नहीं देता। खाने से पहले स्टाफ से पुष्टि करें।",
    },
}


def _find_font_pair() -> tuple[Path | None, Path | None]:
    for reg, bold in _FONT_CANDIDATES:
        if reg.exists():
            return reg, bold if bold.exists() else reg
    return None, None


def build_passport_pdf(
    *,
    holder_name: str,
    lang: str,
    mode: str,
    allergens: list[dict[str, Any]],
    custom_allergies: list[str],
    custom_notes: str,
    emergency_contact: str,
    consent_given: bool,
) -> bytes:
    lang_key = lang if lang in _LABELS else "en"
    c = _LABELS[lang_key]

    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=14)
    pdf.add_page()

    reg_font, bold_font = _find_font_pair()
    if reg_font is not None:
        pdf.add_font("AGUni", "", str(reg_font))
        pdf.add_font("AGUni", "B", str(bold_font or reg_font))
        font_family = "AGUni"
        safe = lambda s: s  # noqa: E731
    else:
        font_family = "Helvetica"
        safe = lambda s: s.encode("latin-1", "replace").decode("latin-1")  # noqa: E731

    # Header banner
    pdf.set_fill_color(15, 118, 110)
    pdf.rect(12, 12, 186, 26, style="F")
    pdf.set_xy(18, 16)
    pdf.set_text_color(215, 236, 230)
    pdf.set_font(font_family, "B", 9)
    pdf.cell(0, 5, safe(c["kicker"]), new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(18)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font(font_family, "B", 18)
    pdf.cell(0, 10, safe(c["title"]), new_x="LMARGIN", new_y="NEXT")

    pdf.set_xy(14, 43)
    pdf.set_text_color(30, 41, 59)
    pdf.set_font(font_family, "", 10)
    pdf.cell(0, 6, safe(f"{c['holder']}: {holder_name}   |   {c['lang']}"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    def write_line(text: str, h: float = 6.0) -> None:
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(pdf.epw, h, safe(text))

    # Saved Allergies
    pdf.set_x(pdf.l_margin)
    pdf.set_font(font_family, "B", 12)
    pdf.set_text_color(15, 118, 110)
    pdf.cell(pdf.epw, 7, safe(c["allergies"]), new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(30, 41, 59)
    pdf.set_font(font_family, "", 11)
    if not allergens and not custom_allergies:
        write_line(c["none"])
    else:
        for a in allergens:
            primary = a.get(f"name_{lang_key}") or a.get("name_en") or a.get("code", "")
            en_name = a.get("name_en", "")
            line = f"- {primary}" + (f" ({en_name})" if lang_key != "en" and en_name and en_name != primary else "")
            write_line(line)
        for ca in custom_allergies:
            write_line(f"- {ca} (Custom)")
    pdf.ln(3)

    # Kitchen Instructions
    pdf.set_x(pdf.l_margin)
    pdf.set_font(font_family, "B", 12)
    pdf.set_text_color(15, 118, 110)
    pdf.cell(pdf.epw, 7, safe(c["instructions"]), new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(30, 41, 59)
    pdf.set_font(font_family, "", 10)
    write_line(custom_notes.strip() or c["default_notes"])
    pdf.ln(3)

    # Emergency Contact (only if explicitly provided AND consent_given)
    if consent_given and emergency_contact.strip():
        pdf.set_x(pdf.l_margin)
        pdf.set_font(font_family, "B", 11)
        pdf.set_text_color(153, 27, 27)
        write_line(f"{c['emergency']}: {emergency_contact.strip()}")
        pdf.ln(3)

    # Detailed section (Cross-contact + Aliases)
    if mode == "detailed":
        pdf.set_x(pdf.l_margin)
        pdf.set_font(font_family, "B", 12)
        pdf.set_text_color(15, 118, 110)
        pdf.cell(pdf.epw, 7, safe(c["cross_contact"]), new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(30, 41, 59)
        pdf.set_font(font_family, "", 10)
        write_line(c["cross_body"])
        pdf.ln(3)

        with_aliases = [a for a in allergens if a.get("alternative_names")]
        if with_aliases:
            pdf.set_x(pdf.l_margin)
            pdf.set_font(font_family, "B", 12)
            pdf.set_text_color(15, 118, 110)
            pdf.cell(pdf.epw, 7, safe(c["aliases"]), new_x="LMARGIN", new_y="NEXT")
            pdf.set_text_color(30, 41, 59)
            pdf.set_font(font_family, "", 10)
            for a in with_aliases:
                primary = a.get(f"name_{lang_key}") or a.get("name_en", "")
                alts = ", ".join(a["alternative_names"][:8])
                write_line(f"- {primary}: {alts}")
            pdf.ln(3)

    # Disclaimer
    pdf.set_font(font_family, "B", 9)
    pdf.set_text_color(100, 116, 139)
    write_line(c["disclaimer"], h=5.0)

    return bytes(pdf.output())
