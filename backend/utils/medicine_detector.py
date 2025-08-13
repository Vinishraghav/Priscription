"""
Medicine Detection Utility

This module provides functionality to detect and extract medicine-related information
from prescription text using pattern matching and NLP techniques.
"""

import re
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

# Common medicine patterns and keywords
MEDICINE_PATTERNS = {
    "antibiotics": [
        r"amoxicillin", r"penicillin", r"azithromycin", r"doxycycline",
        r"ciprofloxacin", r"metronidazole", r"clindamycin"
    ],
    "painkillers": [
        r"ibuprofen", r"acetaminophen", r"paracetamol", r"aspirin",
        r"naproxen", r"diclofenac", r"tramadol"
    ],
    "antacids": [
        r"omeprazole", r"pantoprazole", r"ranitidine", r"famotidine",
        r"calcium carbonate", r"magnesium hydroxide"
    ],
    "vitamins": [
        r"vitamin\s+[a-d]", r"multivitamin", r"calcium", r"iron",
        r"folic acid", r"vitamin b\d+"
    ],
    "diabetes": [
        r"metformin", r"glimepiride", r"glipizide", r"insulin",
        r"gliclazide", r"pioglitazone"
    ],
    "blood_pressure": [
        r"amlodipine", r"lisinopril", r"atenolol", r"losartan",
        r"valsartan", r"hydrochlorothiazide"
    ]
}

DOSAGE_PATTERNS = [
    r"(\d+)\s*(mg|g|ml|mcg|units?)",  # 500mg, 1g, 10ml
    r"(\d+)\s*(tablet|tablets|capsule|capsules|pill|pills)",  # 2 tablets
    r"(\d+)\s*(times?)\s*(daily|weekly|monthly)",  # 3 times daily
    r"(\d+)\s*(hour|hours|day|days|week|weeks)",  # every 6 hours
]

FREQUENCY_PATTERNS = [
    r"(\d+)\s*(times?)\s*(daily|weekly|monthly)",
    r"(once|twice|thrice)\s*(daily|weekly|monthly)",
    r"(every)\s*(\d+)\s*(hour|hours|day|days)",
    r"(as needed|as required|prn)",
    r"(before|after)\s*(breakfast|lunch|dinner|meals)",
    r"(morning|evening|night|bedtime)"
]

INSTRUCTION_PATTERNS = [
    r"(take|use|apply|swallow|inhale)\s+(\d+)\s*(tablet|tablets|capsule|capsules)",
    r"(take|use)\s+(with|without)\s+(food|water|milk)",
    r"(avoid|do not take)\s+(alcohol|grapefruit|dairy)",
    r"(store|keep)\s+(in|at)\s+(refrigerator|room temperature|cool place)",
    r"(complete|finish)\s+(the|full)\s+(course|treatment)",
    r"(consult|contact)\s+(doctor|physician)\s+(if|when)"
]

def detect_medicines(text: str) -> List[Dict[str, Any]]:
    """
    Detect medicines and their details from prescription text.
    
    Args:
        text: Extracted prescription text
        
    Returns:
        List of detected medicines with details
    """
    try:
        medicines = []
        text_lower = text.lower()
        
        # Detect medicines by category
        for category, patterns in MEDICINE_PATTERNS.items():
            for pattern in patterns:
                matches = re.finditer(pattern, text_lower, re.IGNORECASE)
                for match in matches:
                    medicine_name = match.group(0)
                    
                    # Find dosage information near the medicine
                    dosage_info = extract_dosage_info(text, match.start(), match.end())
                    frequency_info = extract_frequency_info(text, match.start(), match.end())
                    instructions = extract_instructions(text, match.start(), match.end())
                    
                    medicine = {
                        "name": medicine_name.title(),
                        "category": category.replace("_", " ").title(),
                        "dosage": dosage_info,
                        "frequency": frequency_info,
                        "instructions": instructions,
                        "confidence": calculate_confidence(dosage_info, frequency_info),
                        "position": {
                            "start": match.start(),
                            "end": match.end()
                        }
                    }
                    
                    # Avoid duplicates
                    if not any(m["name"].lower() == medicine_name for m in medicines):
                        medicines.append(medicine)
        
        # Sort by confidence
        medicines.sort(key=lambda x: x["confidence"], reverse=True)
        
        logger.info(f"Detected {len(medicines)} medicines from text")
        return medicines
        
    except Exception as e:
        logger.error(f"Error detecting medicines: {str(e)}")
        return []

def extract_dosage_info(text: str, start_pos: int, end_pos: int) -> str:
    """Extract dosage information near a medicine name."""
    try:
        # Look for dosage patterns within 100 characters of medicine name
        context_start = max(0, start_pos - 50)
        context_end = min(len(text), end_pos + 50)
        context = text[context_start:context_end]
        
        for pattern in DOSAGE_PATTERNS:
            matches = re.finditer(pattern, context, re.IGNORECASE)
            for match in matches:
                return match.group(0)
        
        return "Dosage not specified"
        
    except Exception as e:
        logger.error(f"Error extracting dosage: {str(e)}")
        return "Dosage not specified"

def extract_frequency_info(text: str, start_pos: int, end_pos: int) -> str:
    """Extract frequency information near a medicine name."""
    try:
        # Look for frequency patterns within 100 characters of medicine name
        context_start = max(0, start_pos - 50)
        context_end = min(len(text), end_pos + 50)
        context = text[context_start:context_end]
        
        for pattern in FREQUENCY_PATTERNS:
            matches = re.finditer(pattern, context, re.IGNORECASE)
            for match in matches:
                return match.group(0)
        
        return "Frequency not specified"
        
    except Exception as e:
        logger.error(f"Error extracting frequency: {str(e)}")
        return "Frequency not specified"

def extract_instructions(text: str, start_pos: int, end_pos: int) -> List[str]:
    """Extract instructions related to a medicine."""
    try:
        instructions = []
        # Look for instructions within 200 characters of medicine name
        context_start = max(0, start_pos - 100)
        context_end = min(len(text), end_pos + 100)
        context = text[context_start:context_end]
        
        for pattern in INSTRUCTION_PATTERNS:
            matches = re.finditer(pattern, context, re.IGNORECASE)
            for match in matches:
                instruction = match.group(0).strip()
                if instruction not in instructions:
                    instructions.append(instruction)
        
        return instructions
        
    except Exception as e:
        logger.error(f"Error extracting instructions: {str(e)}")
        return []

def calculate_confidence(dosage: str, frequency: str) -> float:
    """Calculate confidence score for medicine detection."""
    confidence = 0.5  # Base confidence
    
    # Increase confidence if dosage is found
    if dosage and dosage != "Dosage not specified":
        confidence += 0.2
    
    # Increase confidence if frequency is found
    if frequency and frequency != "Frequency not specified":
        confidence += 0.2
    
    # Increase confidence if both are found
    if (dosage and dosage != "Dosage not specified" and 
        frequency and frequency != "Frequency not specified"):
        confidence += 0.1
    
    return min(confidence, 1.0)

def extract_medicine_summary(text: str) -> Dict[str, Any]:
    """
    Extract a comprehensive medicine summary from prescription text.
    
    Args:
        text: Extracted prescription text
        
    Returns:
        Dictionary with medicine summary
    """
    try:
        medicines = detect_medicines(text)
        
        summary = {
            "total_medicines": len(medicines),
            "categories": {},
            "high_priority": [],
            "moderate_priority": [],
            "low_priority": []
        }
        
        # Categorize medicines by priority
        for medicine in medicines:
            category = medicine["category"]
            if category not in summary["categories"]:
                summary["categories"][category] = 0
            summary["categories"][category] += 1
            
            # Categorize by confidence
            if medicine["confidence"] >= 0.8:
                summary["high_priority"].append(medicine)
            elif medicine["confidence"] >= 0.6:
                summary["moderate_priority"].append(medicine)
            else:
                summary["low_priority"].append(medicine)
        
        return summary
        
    except Exception as e:
        logger.error(f"Error extracting medicine summary: {str(e)}")
        return {
            "total_medicines": 0,
            "categories": {},
            "high_priority": [],
            "moderate_priority": [],
            "low_priority": []
        }

def validate_medicine_interactions(medicines: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Validate potential medicine interactions (mock implementation).
    
    Args:
        medicines: List of detected medicines
        
    Returns:
        List of potential interactions
    """
    # Mock interaction checking (in real app, use drug interaction database)
    interactions = []
    
    medicine_names = [m["name"].lower() for m in medicines]
    
    # Check for common interactions
    if "amoxicillin" in medicine_names and "ibuprofen" in medicine_names:
        interactions.append({
            "medicines": ["Amoxicillin", "Ibuprofen"],
            "severity": "Low",
            "description": "May cause mild stomach upset",
            "recommendation": "Take with food"
        })
    
    if "omeprazole" in medicine_names and "aspirin" in medicine_names:
        interactions.append({
            "medicines": ["Omeprazole", "Aspirin"],
            "severity": "Moderate",
            "description": "May affect aspirin absorption",
            "recommendation": "Take aspirin 2 hours before omeprazole"
        })
    
    return interactions
