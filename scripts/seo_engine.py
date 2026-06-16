import re
import pandas as pd

ADJECTIVES = {
    "waterproof": {"m_sg": "impermeabil", "f_sg": "impermeabilă", "m_pl": "impermeabili", "f_pl": "impermeabile"},
    "slip_resistant": {"m_sg": "antiderapant", "f_sg": "antiderapantă", "m_pl": "antiderapanți", "f_pl": "antiderapante"},
    "flame_resistant": {"m_sg": "ignifug", "f_sg": "ignifugă", "m_pl": "ignifugi", "f_pl": "ignifuge"},
    "high_vis": {"m_sg": "reflectorizant", "f_sg": "reflectorizantă", "m_pl": "reflectorizanți", "f_pl": "reflectorizante"},
    "stretch": {"m_sg": "elastic", "f_sg": "elastică", "m_pl": "elastici", "f_pl": "elastice"},
    "anti_static": {"m_sg": "antistatic", "f_sg": "antistatică", "m_pl": "antistatici", "f_pl": "antistatice"},
    "thermal": {"m_sg": "termoizolant", "f_sg": "termoizolantă", "m_pl": "termoizolanți", "f_pl": "termoizolante"},
}

PHRASES = {
    "steel_toe": "cu bombeu metalic",
    "composite_toe": "cu bombeu compozit",
    "winter": "de iarnă",
    "cut_resistant": "cu protecție la tăiere"
}

# Patterns to match features in text
FEATURE_PATTERNS = {
    "waterproof": [r"waterproof", r"rezistent la ap[aă]", r"impermeabil"],
    "slip_resistant": [r"slip resistant", r"antiderapant", r"rezistent la alunecare", r"sra", r"srb", r"src"],
    "flame_resistant": [r"flame resistant", r"ignifug", r"rezistent la flac[aă]r[aă]", r"anti-foc"],
    "high_vis": [r"hi-vis", r"high visibility", r"reflectorizant", r"vizibilitate ridicat[aă]", r"vizibilitate mare"],
    "stretch": [r"stretch", r"elastic"],
    "anti_static": [r"anti-static", r"antistatic"],
    "thermal": [r"thermal", r"termoizolant", r"izolat", r"izolație", r"căptușit"],
    "steel_toe": [r"steel toe", r"bombeu metalic", r"bombeu din oțel"],
    "composite_toe": [r"composite toe", r"bombeu compozit"],
    "winter": [r"winter", r"iarn[aă]"],
    "cut_resistant": [r"cut resistant", r"rezistent la t[aă]iere", r"protecție la tăiere", r"nivel \w t[aă]iere"]
}

PRODUCT_TYPES = {
    "pantaloni": ("Pantaloni de lucru", "m_pl"),
    "trousers": ("Pantaloni de lucru", "m_pl"),
    "jeans": ("Blugi de lucru", "m_pl"),
    "pantalon": ("Pantaloni de lucru", "m_pl"),
    
    "geaca": ("Geacă de protecție", "f_sg"),
    "geacă": ("Geacă de protecție", "f_sg"),
    "jacket": ("Geacă de protecție", "f_sg"),
    "jacheta": ("Geacă de protecție", "f_sg"),
    "jachetă": ("Geacă de protecție", "f_sg"),
    
    "vesta": ("Vestă de lucru", "f_sg"),
    "vestă": ("Vestă de lucru", "f_sg"),
    "vest": ("Vestă de lucru", "f_sg"),
    
    "bocanci": ("Bocanci de protecție", "m_pl"),
    "boots": ("Bocanci de protecție", "m_pl"),
    "cizme": ("Cizme de protecție", "f_pl"),
    
    "pantofi": ("Pantofi de lucru", "m_pl"),
    "shoes": ("Pantofi de lucru", "m_pl"),
    
    "salopeta": ("Salopetă de lucru", "f_sg"),
    "salopetă": ("Salopetă de lucru", "f_sg"),
    "coverall": ("Salopetă de lucru", "f_sg"),
    "overall": ("Salopetă cu pieptar", "f_sg"),
    
    "manusi": ("Mănuși de protecție", "f_pl"),
    "mănuși": ("Mănuși de protecție", "f_pl"),
    "gloves": ("Mănuși de protecție", "f_pl"),
    
    "sort": ("Șorț de protecție", "m_sg"),
    "șorț": ("Șorț de protecție", "m_sg"),
    "apron": ("Șorț de protecție", "m_sg"),
    
    "halat": ("Halat de lucru", "m_sg"),
    "coat": ("Halat de lucru", "m_sg"),
    
    "tricou": ("Tricou de lucru", "m_sg"),
    "t-shirt": ("Tricou de lucru", "m_sg"),
    "polo": ("Tricou Polo", "m_sg"),
    
    "camasa": ("Cămașă de lucru", "f_sg"),
    "cămașă": ("Cămașă de lucru", "f_sg"),
    "shirt": ("Cămașă de lucru", "f_sg"),
    
    "pulover": ("Pulover de lucru", "m_sg"),
    "sweater": ("Pulover de lucru", "m_sg"),
    
    "hanorac": ("Hanorac de lucru", "m_sg"),
    "hoodie": ("Hanorac de lucru", "m_sg"),
    
    "ochelari": ("Ochelari de protecție", "m_pl"),
    "glasses": ("Ochelari de protecție", "m_pl"),
    
    "casca": ("Cască de protecție", "f_sg"),
    "cască": ("Cască de protecție", "f_sg"),
    "helmet": ("Cască de protecție", "f_sg"),
}

USE_CASES = {
    "industria alimentara": "pentru industria alimentară",
    "industria alimentară": "pentru industria alimentară",
    "constructii": "pentru construcții",
    "construcții": "pentru construcții",
    "medical": "pentru spitale și clinici",
    "sudura": "pentru sudură",
    "bizflame": "pentru medii cu risc de foc",
    "bizweld": "pentru sudori"
}

def determine_product_type(name_en, name_ro):
    combined_names = str(name_ro).lower() + " " + str(name_en).lower()
    
    for key, (ro_type, gender) in PRODUCT_TYPES.items():
        if re.search(r'\b' + re.escape(key) + r'\b', combined_names):
            return ro_type, gender
            
    # Fallback
    return "Echipament de protecție", "m_sg"

def extract_features(text, gender):
    text = str(text).lower()
    found_adjectives = []
    found_phrases = []
    
    for feature_key, patterns in FEATURE_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, text):
                if feature_key in ADJECTIVES:
                    found_adjectives.append(ADJECTIVES[feature_key][gender])
                elif feature_key in PHRASES:
                    found_phrases.append(PHRASES[feature_key])
                break # Only add a feature once
                
    return found_adjectives, found_phrases

def extract_use_case(range_str, collection_str, text_pool):
    combined = (str(range_str) + " " + str(collection_str) + " " + str(text_pool)).lower()
    
    for key, use_case in USE_CASES.items():
        if key in combined:
            return use_case
    return ""

def generate_seo_title(brand, name_ro, name_en, desc_ro, features_ro, color, size, range_str, collection_str):
    # 1. Product Type & Gender
    prod_type, gender = determine_product_type(name_en, name_ro)
    
    # 2. Extract Features from all text sources
    text_pool = f"{name_ro} {name_en} {desc_ro} {features_ro}"
    adj_list, phrase_list = extract_features(text_pool, gender)
    
    # 3. Use Case
    use_case = extract_use_case(range_str, collection_str, text_pool)
    
    # 4. Assemble Title
    # Structure: [Product type] + [Brand] + [Adjectives] + [Phrases] + [Use case] + [Color/Size]
    
    title_parts = [prod_type, brand]
    
    if adj_list:
        title_parts.append(", ".join(adj_list))
    if phrase_list:
        title_parts.append(" ".join(phrase_list))
    if use_case:
        title_parts.append(use_case)
        
    # Append color and size if available
    details = []
    if pd.notna(color) and str(color).strip():
        details.append(str(color).strip())
    if pd.notna(size) and str(size).strip():
        details.append(f"Mărimea {str(size).strip()}")
        
    title = " ".join(title_parts)
    if details:
        title += " - " + ", ".join(details)
        
    # Formatting cleanup
    title = re.sub(r'\s+', ' ', title).strip()
    
    # Cap length reasonably if needed, but usually this formula stays < 120 chars.
    if len(title) > 130:
        # If too long, maybe drop use case or some features, but let's keep it simple for now
        pass
        
    return title
