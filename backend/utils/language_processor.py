"""
Language Processing Utility

This module provides functionality for processing multi-language text
from OCR results and handling language-specific features.
"""

import re
from typing import Dict, List, Any, Optional
import logging

logger = logging.getLogger(__name__)

# Language-specific patterns and configurations
LANGUAGE_CONFIGS = {
    "eng": {
        "name": "English",
        "script": "Latin",
        "medicine_patterns": [
            r"\b[A-Z][a-z]+(?:[-\s][A-Z][a-z]+)*\b",  # Medicine names
            r"\d+\s*(mg|g|ml|mcg|units?)",  # Dosages
            r"\d+\s*(times?)\s*(daily|weekly|monthly)"  # Frequency
        ],
        "date_patterns": [
            r"\d{1,2}[/-]\d{1,2}[/-]\d{2,4}",  # DD/MM/YYYY
            r"\d{4}-\d{2}-\d{2}"  # YYYY-MM-DD
        ]
    },
    "tam": {
        "name": "Tamil",
        "script": "Tamil",
        "medicine_patterns": [
            r"[\u0B80-\u0BFF]+",  # Tamil script
            r"\d+\s*(மி.கி|கி|மி.லி)",  # Tamil dosages
            r"\d+\s*(முறை|நாள்|வாரம்)"  # Tamil frequency
        ],
        "date_patterns": [
            r"\d{1,2}[/-]\d{1,2}[/-]\d{2,4}",
            r"[\u0B80-\u0BFF]+\s+\d{1,2}"  # Tamil month names
        ]
    },
    "hin": {
        "name": "Hindi",
        "script": "Devanagari",
        "medicine_patterns": [
            r"[\u0900-\u097F]+",  # Devanagari script
            r"\d+\s*(मि.ग्रा|ग्रा|मि.ली)",  # Hindi dosages
            r"\d+\s*(बार|दिन|सप्ताह)"  # Hindi frequency
        ],
        "date_patterns": [
            r"\d{1,2}[/-]\d{1,2}[/-]\d{2,4}",
            r"[\u0900-\u097F]+\s+\d{1,2}"  # Hindi month names
        ]
    }
}

def process_multilingual_text(text: str, primary_language: str = "eng") -> str:
    """
    Process multilingual text with language-specific enhancements.
    
    Args:
        text: Raw OCR text
        primary_language: Primary language code
        
    Returns:
        Processed text with enhancements
    """
    try:
        if not text:
            return text
        
        # Basic text cleaning
        processed_text = clean_text(text)
        
        # Language-specific processing
        if primary_language in LANGUAGE_CONFIGS:
            processed_text = apply_language_specific_processing(
                processed_text, primary_language
            )
        
        # Detect and handle mixed language text
        detected_languages = detect_languages(processed_text)
        if len(detected_languages) > 1:
            processed_text = handle_mixed_language_text(processed_text, detected_languages)
        
        # Post-processing enhancements
        processed_text = enhance_text_structure(processed_text)
        
        logger.info(f"Processed text with languages: {detected_languages}")
        return processed_text
        
    except Exception as e:
        logger.error(f"Error processing multilingual text: {str(e)}")
        return text

def clean_text(text: str) -> str:
    """Clean and normalize text."""
    try:
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove special characters that might be OCR artifacts
        text = re.sub(r'[^\w\s\-.,;:!?()/\n]', '', text)
        
        # Fix common OCR errors
        text = fix_common_ocr_errors(text)
        
        # Normalize line endings
        text = text.replace('\r\n', '\n').replace('\r', '\n')
        
        return text.strip()
        
    except Exception as e:
        logger.error(f"Error cleaning text: {str(e)}")
        return text

def fix_common_ocr_errors(text: str) -> str:
    """Fix common OCR recognition errors."""
    try:
        # Common OCR substitutions
        ocr_fixes = {
            '0': 'O',  # Zero to O
            '1': 'l',  # One to lowercase L
            '5': 'S',  # Five to S
            '8': 'B',  # Eight to B
            'rn': 'm',  # rn to m
            'cl': 'd',  # cl to d
            'vv': 'w',  # vv to w
        }
        
        for wrong, correct in ocr_fixes.items():
            text = text.replace(wrong, correct)
        
        return text
        
    except Exception as e:
        logger.error(f"Error fixing OCR errors: {str(e)}")
        return text

def apply_language_specific_processing(text: str, language: str) -> str:
    """Apply language-specific text processing."""
    try:
        config = LANGUAGE_CONFIGS.get(language, LANGUAGE_CONFIGS["eng"])
        
        # Apply language-specific patterns
        for pattern in config["medicine_patterns"]:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                # Enhance medicine names (capitalize, etc.)
                if language == "eng":
                    text = text[:match.start()] + match.group(0).title() + text[match.end():]
        
        return text
        
    except Exception as e:
        logger.error(f"Error applying language-specific processing: {str(e)}")
        return text

def detect_languages(text: str) -> List[str]:
    """Detect languages present in the text."""
    try:
        detected = []
        
        # Check for Tamil script
        if re.search(r'[\u0B80-\u0BFF]', text):
            detected.append("tam")
        
        # Check for Hindi script
        if re.search(r'[\u0900-\u097F]', text):
            detected.append("hin")
        
        # Check for English/Latin script
        if re.search(r'[a-zA-Z]', text):
            detected.append("eng")
        
        # If no specific script detected, assume English
        if not detected:
            detected.append("eng")
        
        return detected
        
    except Exception as e:
        logger.error(f"Error detecting languages: {str(e)}")
        return ["eng"]

def handle_mixed_language_text(text: str, languages: List[str]) -> str:
    """Handle text with multiple languages."""
    try:
        # For mixed language text, preserve structure
        # In a real implementation, you might want to:
        # 1. Segment text by language
        # 2. Process each segment separately
        # 3. Recombine with proper formatting
        
        # For now, just add language markers
        if len(languages) > 1:
            text = f"[Mixed Language Text: {', '.join(languages)}]\n{text}"
        
        return text
        
    except Exception as e:
        logger.error(f"Error handling mixed language text: {str(e)}")
        return text

def enhance_text_structure(text: str) -> str:
    """Enhance text structure and formatting."""
    try:
        # Split into lines
        lines = text.split('\n')
        enhanced_lines = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Enhance medicine lines
            if is_medicine_line(line):
                line = enhance_medicine_line(line)
            
            # Enhance instruction lines
            if is_instruction_line(line):
                line = enhance_instruction_line(line)
            
            enhanced_lines.append(line)
        
        return '\n'.join(enhanced_lines)
        
    except Exception as e:
        logger.error(f"Error enhancing text structure: {str(e)}")
        return text

def is_medicine_line(line: str) -> bool:
    """Check if a line contains medicine information."""
    medicine_indicators = [
        r'\d+\s*(mg|g|ml|mcg|units?)',
        r'\d+\s*(tablet|tablets|capsule|capsules)',
        r'\d+\s*(times?)\s*(daily|weekly|monthly)',
        r'(take|use|apply|swallow)',
        r'(morning|evening|night|bedtime)'
    ]
    
    for pattern in medicine_indicators:
        if re.search(pattern, line, re.IGNORECASE):
            return True
    
    return False

def is_instruction_line(line: str) -> bool:
    """Check if a line contains instructions."""
    instruction_indicators = [
        r'(avoid|do not|never)',
        r'(with|without)\s+(food|water|milk)',
        r'(store|keep|refrigerate)',
        r'(consult|contact|call)\s+(doctor|physician)',
        r'(complete|finish)\s+(course|treatment)'
    ]
    
    for pattern in instruction_indicators:
        if re.search(pattern, line, re.IGNORECASE):
            return True
    
    return False

def enhance_medicine_line(line: str) -> str:
    """Enhance medicine line formatting."""
    try:
        # Add bullet point if not present
        if not line.startswith(('•', '-', '*', '1.', '2.', '3.')):
            line = f"• {line}"
        
        return line
        
    except Exception as e:
        logger.error(f"Error enhancing medicine line: {str(e)}")
        return line

def enhance_instruction_line(line: str) -> str:
    """Enhance instruction line formatting."""
    try:
        # Add instruction marker
        if not line.startswith(('→', '→', '>', 'Note:')):
            line = f"→ {line}"
        
        return line
        
    except Exception as e:
        logger.error(f"Error enhancing instruction line: {str(e)}")
        return line

def extract_structured_data(text: str, language: str = "eng") -> Dict[str, Any]:
    """
    Extract structured data from processed text.
    
    Args:
        text: Processed text
        language: Language code
        
    Returns:
        Dictionary with structured data
    """
    try:
        structured_data = {
            "patient_info": extract_patient_info(text, language),
            "prescription_date": extract_prescription_date(text, language),
            "doctor_info": extract_doctor_info(text, language),
            "medicines": extract_medicine_list(text, language),
            "instructions": extract_instructions(text, language),
            "pharmacy_info": extract_pharmacy_info(text, language)
        }
        
        return structured_data
        
    except Exception as e:
        logger.error(f"Error extracting structured data: {str(e)}")
        return {}

def extract_patient_info(text: str, language: str) -> Dict[str, str]:
    """Extract patient information."""
    try:
        patient_info = {}
        
        # Extract patient name
        name_patterns = [
            r"Patient\s*Name[:\s]*([^\n]+)",
            r"Name[:\s]*([^\n]+)",
            r"பெயர்[:\s]*([^\n]+)",  # Tamil
            r"नाम[:\s]*([^\n]+)"  # Hindi
        ]
        
        for pattern in name_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                patient_info["name"] = match.group(1).strip()
                break
        
        # Extract age
        age_patterns = [
            r"Age[:\s]*(\d+)",
            r"வயது[:\s]*(\d+)",  # Tamil
            r"उम्र[:\s]*(\d+)"  # Hindi
        ]
        
        for pattern in age_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                patient_info["age"] = match.group(1)
                break
        
        return patient_info
        
    except Exception as e:
        logger.error(f"Error extracting patient info: {str(e)}")
        return {}

def extract_prescription_date(text: str, language: str) -> str:
    """Extract prescription date."""
    try:
        config = LANGUAGE_CONFIGS.get(language, LANGUAGE_CONFIGS["eng"])
        
        for pattern in config["date_patterns"]:
            match = re.search(pattern, text)
            if match:
                return match.group(0)
        
        return "Date not found"
        
    except Exception as e:
        logger.error(f"Error extracting prescription date: {str(e)}")
        return "Date not found"

def extract_doctor_info(text: str, language: str) -> Dict[str, str]:
    """Extract doctor information."""
    try:
        doctor_info = {}
        
        # Extract doctor name
        doctor_patterns = [
            r"Doctor[:\s]*([^\n]+)",
            r"Dr\.[\s]*([^\n]+)",
            r"மருத்துவர்[:\s]*([^\n]+)",  # Tamil
            r"डॉक्टर[:\s]*([^\n]+)"  # Hindi
        ]
        
        for pattern in doctor_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                doctor_info["name"] = match.group(1).strip()
                break
        
        return doctor_info
        
    except Exception as e:
        logger.error(f"Error extracting doctor info: {str(e)}")
        return {}

def extract_medicine_list(text: str, language: str) -> List[Dict[str, str]]:
    """Extract medicine list from text."""
    try:
        medicines = []
        lines = text.split('\n')
        
        for line in lines:
            if is_medicine_line(line):
                medicine = parse_medicine_line(line, language)
                if medicine:
                    medicines.append(medicine)
        
        return medicines
        
    except Exception as e:
        logger.error(f"Error extracting medicine list: {str(e)}")
        return []

def parse_medicine_line(line: str, language: str) -> Optional[Dict[str, str]]:
    """Parse a single medicine line."""
    try:
        # Basic parsing (in real app, use more sophisticated NLP)
        medicine = {
            "name": line,
            "dosage": "",
            "frequency": "",
            "instructions": ""
        }
        
        # Extract dosage
        dosage_match = re.search(r'(\d+\s*(mg|g|ml|mcg|units?))', line, re.IGNORECASE)
        if dosage_match:
            medicine["dosage"] = dosage_match.group(1)
        
        # Extract frequency
        freq_match = re.search(r'(\d+\s*(times?)\s*(daily|weekly|monthly))', line, re.IGNORECASE)
        if freq_match:
            medicine["frequency"] = freq_match.group(1)
        
        return medicine
        
    except Exception as e:
        logger.error(f"Error parsing medicine line: {str(e)}")
        return None

def extract_instructions(text: str, language: str) -> List[str]:
    """Extract general instructions."""
    try:
        instructions = []
        lines = text.split('\n')
        
        for line in lines:
            if is_instruction_line(line):
                instructions.append(line.strip())
        
        return instructions
        
    except Exception as e:
        logger.error(f"Error extracting instructions: {str(e)}")
        return []

def extract_pharmacy_info(text: str, language: str) -> Dict[str, str]:
    """Extract pharmacy information."""
    try:
        pharmacy_info = {}
        
        # Extract pharmacy name
        pharmacy_patterns = [
            r"Pharmacy[:\s]*([^\n]+)",
            r"மருந்தகம்[:\s]*([^\n]+)",  # Tamil
            r"फार्मेसी[:\s]*([^\n]+)"  # Hindi
        ]
        
        for pattern in pharmacy_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                pharmacy_info["name"] = match.group(1).strip()
                break
        
        # Extract phone number
        phone_match = re.search(r'Phone[:\s]*([\d\-\+\(\)\s]+)', text, re.IGNORECASE)
        if phone_match:
            pharmacy_info["phone"] = phone_match.group(1).strip()
        
        return pharmacy_info
        
    except Exception as e:
        logger.error(f"Error extracting pharmacy info: {str(e)}")
        return {}
