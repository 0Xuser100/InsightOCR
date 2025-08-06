import os
import base64
import logging
import asyncio
import tempfile
from typing import Optional
from datetime import datetime
from pathlib import Path

from nicegui import ui, app
from openai import OpenAI
from dotenv import load_dotenv
from PIL import Image
import io

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

class Config:
    """Configuration class for managing environment variables and settings."""
    HF_TOKEN = os.getenv("HF_TOKEN")
    OPENAI_TOKEN = os.getenv("OPENAI_API_KEY")
    MAX_IMAGE_SIZE = (3000, 3000)
    ALLOWED_FORMATS = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp'}
    
    # Model configurations
    QWEN_MODEL = "Qwen/Qwen2.5-VL-72B-Instruct:nebius"
    OPENAI_MODEL = "gpt-4o-mini"
    
    @classmethod
    def validate(cls):
        """Validate required environment variables."""
        if not cls.HF_TOKEN or not cls.OPENAI_TOKEN:
            raise EnvironmentError(
                "HF_TOKEN and OPENAI_API_KEY must be set in the .env file"
            )

Config.validate()

class OCRProcessor:
    """Handles OCR processing using Qwen model."""
    
    def __init__(self):
        self.client = OpenAI(
            base_url="https://router.huggingface.co/v1",
            api_key=Config.HF_TOKEN
        )
    
    async def extract_text(self, base64_image: str, language_hint: str = "") -> str:
        """Extract text from image using Qwen model."""
        try:
            prompt = (
                "Extract all visible printed or handwritten text from this image as accurately and cleanly as possible. "
                "Do not summarize or explain. Just return the extracted text clearly."
            )
            
            if language_hint:
                prompt += f" The text is likely in {language_hint}."
            
            response = self.client.chat.completions.create(
                model=Config.QWEN_MODEL,
                messages=[{
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}}
                    ]
                }],
                temperature=0.1,
                max_tokens=4000
            )
            
            extracted_text = response.choices[0].message.content.strip()
            logger.info(f"Successfully extracted {len(extracted_text)} characters of text")
            return extracted_text
            
        except Exception as e:
            logger.error(f"Error in OCR extraction: {str(e)}")
            raise Exception(f"OCR extraction failed: {str(e)}")

class TextAnalyzer:
    """Handles text analysis using OpenAI GPT model."""
    
    def __init__(self):
        self.client = OpenAI(api_key=Config.OPENAI_TOKEN)
    
    async def analyze_text(self, ocr_text: str, analysis_language: str = "arabic") -> str:
        """Analyze extracted text and return conversational insights."""
        try:
            language_instruction = f"Please respond in {analysis_language}." if analysis_language else ""
            
            prompt = f"""
            {language_instruction}
            You are an expert assistant analyzing text extracted from an image. Provide direct, conversational insights like ChatGPT would - no headers, no sections, just natural flowing analysis.
            
            Analyze this text and provide insights about:
            - What this document is about and its purpose
            - Key points, findings, or important information
            - Any notable patterns, details, or anomalies
            - Actionable recommendations or next steps if relevant
            
            Be conversational, insightful, and direct. Don't use section headers or bullet points - just write naturally as if explaining to a friend.
            
            TEXT TO ANALYZE:
            {ocr_text}
            """
            
            response = self.client.chat.completions.create(
                model=Config.OPENAI_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.4
            )
            
            analysis = response.choices[0].message.content.strip()
            logger.info("Successfully analyzed text")
            return analysis
                
        except Exception as e:
            logger.error(f"Error in text analysis: {str(e)}")
            raise Exception(f"Text analysis failed: {str(e)}")

class ImageProcessor:
    """Handles image preprocessing and validation."""
    
    @staticmethod
    def validate_and_prepare_image(image_content: bytes) -> tuple[Image.Image, str]:
        """Validate and prepare image for processing."""
        try:
            # Load image from bytes
            image = Image.open(io.BytesIO(image_content))
            
            # Resize if too large
            if image.width > Config.MAX_IMAGE_SIZE[0] or image.height > Config.MAX_IMAGE_SIZE[1]:
                image.thumbnail(Config.MAX_IMAGE_SIZE, Image.Resampling.LANCZOS)
                logger.info(f"Resized image to {image.size}")
            
            # Convert to RGB if necessary
            if image.mode not in ('RGB', 'L'):
                image = image.convert('RGB')
                logger.info(f"Converted image mode from {image.mode} to RGB")
            
            # Save to temporary file
            with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp_file:
                image.save(tmp_file.name, 'JPEG', quality=95)
                temp_path = tmp_file.name
            
            return image, temp_path
            
        except Exception as e:
            logger.error(f"Error in image validation: {str(e)}")
            raise Exception(f"Image validation failed: {str(e)}")
    
    @staticmethod
    def encode_image_to_base64(image_path: str) -> str:
        """Encode image file to base64 string."""
        try:
            with open(image_path, "rb") as image_file:
                return base64.b64encode(image_file.read()).decode("utf-8")
        finally:
            # Clean up temporary file
            if os.path.exists(image_path):
                os.unlink(image_path)

class InsightOCR:
    """Main application class combining OCR and analysis functionality."""
    
    def __init__(self):
        self.ocr_processor = OCRProcessor()
        self.text_analyzer = TextAnalyzer()
        self.image_processor = ImageProcessor()
    
    async def process_image(
        self,
        image_content: bytes,
        language_hint: str = "",
        analysis_language: str = "arabic"
    ) -> dict:
        """Process image through OCR and analysis pipeline."""
        
        start_time = datetime.now()
        result = {
            "status": "processing",
            "analysis": "",
            "error": None,
            "processing_time": 0
        }
        
        try:
            # Validate and prepare image
            logger.info("Starting image processing...")
            processed_image, temp_path = self.image_processor.validate_and_prepare_image(image_content)
            
            # Encode image
            base64_image = self.image_processor.encode_image_to_base64(temp_path)
            
            # Extract text
            logger.info("Extracting text from image...")
            ocr_text = await self.ocr_processor.extract_text(base64_image, language_hint)
            
            if not ocr_text.strip():
                result["status"] = "warning"
                result["error"] = "No text detected in the image"
                return result
            
            # Analyze text
            logger.info("Analyzing extracted text...")
            analysis = await self.text_analyzer.analyze_text(ocr_text, analysis_language)
            result["analysis"] = analysis
            
            # Calculate processing time
            end_time = datetime.now()
            result["processing_time"] = (end_time - start_time).total_seconds()
            result["status"] = "success"
            
            logger.info(f"Processing completed in {result['processing_time']:.2f} seconds")
            return result
            
        except Exception as e:
            logger.error(f"Processing failed: {str(e)}")
            result["status"] = "error"
            result["error"] = str(e)
            result["processing_time"] = (datetime.now() - start_time).total_seconds()
            return result

# Global processor instance
processor = InsightOCR()

# UI Components
class OCRApp:
    def __init__(self):
        self.uploaded_file = None
        self.result_area = None
        self.language_hint = ""
        self.analysis_language = "arabic"
        self.processing = False
    
    async def handle_upload(self, e):
        """Handle file upload."""
        if e.content:
            # Read the content from SpooledTemporaryFile
            e.content.seek(0)  # Reset file pointer to beginning
            self.uploaded_file = e.content.read()
            ui.notify("Image uploaded successfully!", type='positive')
        else:
            ui.notify("Please upload a valid image file", type='negative')
    
    async def process_image(self):
        """Process the uploaded image."""
        if not self.uploaded_file:
            ui.notify("Please upload an image first", type='warning')
            return
        
        if self.processing:
            ui.notify("Processing in progress...", type='info')
            return
        
        self.processing = True
        self.result_area.clear()
        
        with self.result_area:
            ui.spinner(size='lg')
            ui.label("Processing image... Please wait")
        
        try:
            # Process image
            result = await processor.process_image(
                self.uploaded_file,
                self.language_hint,
                self.analysis_language
            )
            
            # Display results
            self.result_area.clear()
            with self.result_area:
                if result["status"] == "error":
                    ui.markdown(f"❌ **Error:** {result['error']}")
                elif result["status"] == "warning":
                    ui.markdown(f"⚠️ **Warning:** {result['error']}")
                else:
                    ui.markdown(result["analysis"])
                    ui.label(f"⏱️ Processed in {result['processing_time']:.1f} seconds").classes("text-gray-500 text-sm mt-2")
        
        except Exception as e:
            self.result_area.clear()
            with self.result_area:
                ui.markdown(f"❌ **Error:** {str(e)}")
        
        finally:
            self.processing = False
    
    def create_ui(self):
        """Create the main UI."""
        ui.page_title("InsightOCR - AI Text Analysis")
        
        with ui.column().classes('w-full max-w-4xl mx-auto p-4'):
            # Header
            ui.markdown("# 🔍 InsightOCR - AI Text Analysis")
            ui.markdown("Upload an image containing text to get instant AI insights")
            ui.separator()
            
            # Main content
            with ui.row().classes('w-full gap-4'):
                # Left column - Controls
                with ui.column().classes('w-1/3'):
                    ui.markdown("### Upload Image")
                    
                    # File upload
                    ui.upload(
                        on_upload=self.handle_upload,
                        auto_upload=True,
                        max_file_size=10_000_000  # 10MB
                    ).props('accept=".jpg,.jpeg,.png,.gif,.bmp,.webp"').classes('w-full')
                    
                    ui.separator()
                    
                    # Advanced options
                    ui.markdown("### Options")
                    
                    # Language hint
                    ui.input(
                        "Language Hint (optional)",
                        placeholder="e.g., Arabic, English, Chinese"
                    ).bind_value(self, 'language_hint').classes('w-full')
                    
                    # Analysis language
                    ui.select(
                        ["arabic", "english", "french", "spanish", "chinese"],
                        value="arabic",
                        label="Analysis Language"
                    ).bind_value(self, 'analysis_language').classes('w-full')
                    
                    ui.separator()
                    
                    # Process button
                    ui.button(
                        "🚀 Analyze Image",
                        on_click=self.process_image
                    ).props('size=lg').classes('w-full')
                
                # Right column - Results
                with ui.column().classes('w-2/3'):
                    ui.markdown("### AI Analysis")
                    with ui.card().classes('w-full min-h-96'):
                        self.result_area = ui.column().classes('p-4')
                        with self.result_area:
                            ui.markdown("*Upload an image and click 'Analyze Image' to get started*")
            
            # Footer
            ui.separator()
            ui.markdown("**Note:** Get instant conversational analysis - direct insights like ChatGPT!")
            ui.markdown("**Supported formats:** JPG, PNG, GIF, BMP, WebP")

def main():
    """Main application entry point."""
    app_instance = OCRApp()
    app_instance.create_ui()
    
    # Configure and run
    ui.run(
        title="InsightOCR",
        host="0.0.0.0",
        port=8080,
        show=True,
        dark=False
    )

if __name__ in {"__main__", "__mp_main__"}:
    main()