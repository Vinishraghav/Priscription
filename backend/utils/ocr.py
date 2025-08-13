import os
import pytesseract
from PIL import Image, ImageFilter, ImageOps
import io
import os
from typing import Optional, Dict, Any
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Set the path to your Tesseract OCR executable with environment override
pytesseract.pytesseract.tesseract_cmd = os.environ.get(
    "TESSERACT_CMD",
    r"C:\\Program Files\\Tesseract-OCR\\tesseract.exe"
)

class OCRProcessor:
    """Advanced OCR processor for prescription images."""
    
    def __init__(self):
        self.supported_formats = ['png', 'jpg', 'jpeg', 'tiff', 'bmp']
        self.max_file_size = 10 * 1024 * 1024  # 10MB
        
    def validate_image(self, file_content: bytes, filename: str) -> Dict[str, Any]:
        """Validate uploaded image file."""
        try:
            # Check file size
            if len(file_content) > self.max_file_size:
                raise ValueError(f"File size exceeds maximum limit of {self.max_file_size // (1024*1024)}MB")
            
            # Check file extension
            file_ext = filename.lower().split('.')[-1]
            if file_ext not in self.supported_formats:
                raise ValueError(f"Unsupported file format. Supported formats: {', '.join(self.supported_formats)}")
            
            # Try to open image
            image = Image.open(io.BytesIO(file_content))
            
            # Check image dimensions
            width, height = image.size
            if width < 100 or height < 100:
                raise ValueError("Image dimensions too small. Minimum size: 100x100 pixels")
            
            return {
                "valid": True,
                "format": file_ext,
                "size": len(file_content),
                "dimensions": (width, height),
                "mode": image.mode
            }
            
        except Exception as e:
            logger.error(f"Image validation failed: {str(e)}")
            return {
                "valid": False,
                "error": str(e)
            }
    
    def preprocess_image(self, image: Image.Image, mode: str = 'auto') -> Image.Image:
        """Preprocess image for better OCR results with selectable modes."""
        try:
            # Normalize to RGB by default
            if image.mode not in ('RGB', 'L'):
                image = image.convert('RGB')

            mode = (mode or 'auto').lower()

            if mode == 'grayscale':
                return image.convert('L')
            
            if mode == 'binary':
                gray = image.convert('L')
                return gray.point(lambda p: 255 if p > 160 else 0, mode='1').convert('L')

            if mode == 'sharpen':
                return image.filter(ImageFilter.SHARPEN)

            if mode == 'contrast':
                gray = image.convert('L')
                # Auto contrast with slight cutoff to reduce noise
                return ImageOps.autocontrast(gray, cutoff=2)

            if mode == 'denoise':
                # Simple denoise via median filter
                gray = image.convert('L')
                return gray.filter(ImageFilter.MedianFilter(size=3))

            # Auto: light normalization
            gray = image.convert('L')
            gray = ImageOps.autocontrast(gray, cutoff=1)
            return gray
        except Exception as e:
            logger.error(f"Image preprocessing failed: {str(e)}")
            return image
    
    def extract_text(self, image: Image.Image, language: str = 'eng', config: str = '--psm 6', preprocessing: str = 'auto') -> Dict[str, Any]:
        """Extract text from image with detailed results."""
        try:
            # Preprocess image
            processed_image = self.preprocess_image(image, mode=preprocessing)
            
            # Extract text with confidence scores and language
            data = pytesseract.image_to_data(
                processed_image,
                output_type=pytesseract.Output.DICT,
                lang=language,
                config=config
            )
            
            # Extract text
            text = pytesseract.image_to_string(processed_image, lang=language, config=config)
            
            # Calculate confidence (conf values can be float strings)
            confidences = []
            for c in data.get('conf', []):
                try:
                    val = float(c)
                    if val >= 0:
                        confidences.append(val)
                except Exception:
                    continue
            avg_confidence = sum(confidences) / len(confidences) if confidences else 0
            
            return {
                "success": True,
                "text": text.strip(),
                "confidence": avg_confidence,
                "word_count": len(text.split()),
                "char_count": len(text),
                "processing_time": 0  # You can add timing here
            }
            
        except Exception as e:
            logger.error(f"Text extraction failed: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "text": "",
                "confidence": 0
            }

# Global OCR processor instance
ocr_processor = OCRProcessor()

async def extract_text_from_image(file, language: str = 'eng', confidence_threshold: float = 0.7, preprocessing: str = 'auto') -> str:
    """
    Extract text from an uploaded image file using Tesseract OCR.
    
    Args:
        file: UploadFile object from FastAPI
        language: OCR language code
        confidence_threshold: Minimum confidence threshold (unused placeholder)
        preprocessing: Preprocessing mode (unused placeholder)
        
    Returns:
        str: Extracted text from the image
    """
    try:
        # Read the uploaded file content
        content = await file.read()
        
        # Validate image
        validation = ocr_processor.validate_image(content, file.filename)
        if not validation["valid"]:
            raise Exception(f"Image validation failed: {validation['error']}")
        
        # Open the image using PIL
        image = Image.open(io.BytesIO(content))
        
        # Simple preprocessing hook
        image = ocr_processor.preprocess_image(image, mode=preprocessing)
        
        # Extract text with language
        result = ocr_processor.extract_text(image, language=language, preprocessing=preprocessing)

        # Fallback to English if language pack is missing or text is empty
        if (not result["success"] or not result.get("text")) and language != 'eng':
            logger.warning(
                f"Primary OCR language '{language}' failed or returned empty text. Falling back to 'eng'."
            )
            result = ocr_processor.extract_text(image, language='eng', preprocessing=preprocessing)
        
        if not result["success"]:
            raise Exception(f"OCR processing failed: {result['error']}")
        
        # Rewind uploaded file so callers can read again if needed
        try:
            file.file.seek(0)
        except Exception:
            pass
        
        logger.info(f"Successfully extracted text from {file.filename}. Confidence: {result['confidence']:.1f}")
        
        return result["text"]
        
    except Exception as e:
        logger.error(f"Error processing image {file.filename}: {str(e)}")
        raise Exception(f"Error processing image: {str(e)}")

def extract_text_from_image_path(image_path: str) -> str:
    """
    Extract text from an image file at the specified path.
    
    Args:
        image_path (str): Path to the image file
        
    Returns:
        str: Extracted text from the image
    """
    try:
        # Check if file exists
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"Image file not found: {image_path}")
        
        # Open the image using PIL
        image = Image.open(image_path)
        
        # Extract text
        result = ocr_processor.extract_text(image)
        
        if not result["success"]:
            raise Exception(f"OCR processing failed: {result['error']}")
        
        logger.info(f"Successfully extracted text from {image_path}. Confidence: {result['confidence']:.1f}%")
        
        return result["text"]
        
    except Exception as e:
        logger.error(f"Error processing image {image_path}: {str(e)}")
        raise Exception(f"Error processing image: {str(e)}")

def get_ocr_info() -> Dict[str, Any]:
    """Get OCR system information."""
    try:
        # Get Tesseract version
        version = pytesseract.get_tesseract_version()
        
        return {
            "tesseract_version": str(version),
            "tesseract_path": pytesseract.pytesseract.tesseract_cmd,
            "supported_formats": ocr_processor.supported_formats,
            "max_file_size": ocr_processor.max_file_size,
            "status": "ready"
        }
    except Exception as e:
        return {
            "error": str(e),
            "status": "error"
        }
