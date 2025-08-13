#!/usr/bin/env python3
"""
Prescription OCR Text Extraction Script

This script extracts text from prescription images using Tesseract OCR.
It automatically loads an image from the specified folder and extracts text.
"""

import os
import pytesseract
from PIL import Image
import sys

def extract_text_from_prescription():
    """
    Extract text from a prescription image using Tesseract OCR.
    
    Returns:
        str: Extracted text from the image
    """
    
    # Step 1: Set the Tesseract executable path
    # Configure pytesseract to use the correct Tesseract installation
    pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    
    # Step 2: Define the image path
    # Set the folder path where prescription images are stored
    image_folder = r"C:\Users\vinis\prescription_extraction\images"
    
    # Set the specific image filename
    image_filename = "prescription1.png"
    
    # Create the full path to the image
    image_path = os.path.join(image_folder, image_filename)
    
    # Step 3: Check if the image file exists
    if not os.path.exists(image_path):
        print(f"Error: Image file not found at {image_path}")
        print("Please ensure the image file 'prescription1.png' exists in the specified folder.")
        return None
    
    try:
        # Step 4: Load the image using Pillow (PIL)
        print(f"Loading image from: {image_path}")
        image = Image.open(image_path)
        
        # Step 5: Extract text from the image using Tesseract OCR
        print("Extracting text from image...")
        extracted_text = pytesseract.image_to_string(image)
        
        # Step 6: Return the extracted text
        return extracted_text
        
    except Exception as e:
        print(f"Error processing image: {str(e)}")
        return None

def main():
    """
    Main function to run the prescription OCR extraction.
    """
    print("=== Prescription OCR Text Extraction ===")
    print("Starting text extraction process...")
    print()
    
    # Extract text from the prescription image
    extracted_text = extract_text_from_prescription()
    
    if extracted_text:
        print("=== EXTRACTED TEXT ===")
        print(extracted_text)
        print("=== END OF EXTRACTED TEXT ===")
    else:
        print("Failed to extract text from the image.")
        sys.exit(1)

if __name__ == "__main__":
    main()
