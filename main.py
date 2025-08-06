import os
import base64
import json
import logging
from typing import Dict, Any, Optional, Tuple
from datetime import datetime
from pathlib import Path
import tempfile
import gradio as gr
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
    OUTPUT_DIR = Path("outputs")
    MAX_IMAGE_SIZE = (3000, 3000)  # Maximum image dimensions
    ALLOWED_FORMATS = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp'}
    
    # Model configurations
    QWEN_MODEL = "Qwen/Qwen2.5-VL-72B-Instruct:nebius"
    OPENAI_MODEL = "gpt-4o-mini"  # Updated to use a valid model
    
    @classmethod
    def validate(cls):
        """Validate required environment variables."""
        if not cls.HF_TOKEN or not cls.OPENAI_TOKEN:
            raise EnvironmentError(
                "HF_TOKEN and OPENAI_API_KEY must be set in the .env file"
            )
        
        # Create output directory if it doesn't exist
        cls.OUTPUT_DIR.mkdir(exist_ok=True)

Config.validate()

class OCRProcessor:
    """Handles OCR processing using Qwen model."""
    
    def __init__(self):
        self.client = OpenAI(
            base_url="https://router.huggingface.co/v1",
            api_key=Config.HF_TOKEN
        )
    
    def extract_text(self, base64_image: str, language_hint: str = "") -> str:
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
                temperature=0.1,  # Lower temperature for more accurate extraction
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
    
    def analyze_text(self, ocr_text: str, analysis_language: str = "arabic") -> Dict[str, Any]:
        """Analyze extracted text and return structured insights."""
        try:
            language_instruction = f"Please provide your analysis in {analysis_language}." if analysis_language else ""
            
            prompt = f"""
            {language_instruction}
            You are an expert assistant. The following is text extracted via OCR from an image.
            Please analyze it carefully and return a structured JSON output that includes:
            
            1. "summary": A concise summary of the content
            2. "key_insights": List of critical insights, risks, or anomalies
            3. "topics": Detected topics or categories
            4. "language_info": {{
                "detected_language": "The language of the text",
                "tone": "The tone/style of writing"
            }}
            5. "recommendations": Any actionable recommendations based on the content
            6. "confidence": Your confidence level in the analysis (high/medium/low)
            
            Return ONLY valid JSON, no additional text.
            
            OCR TEXT:
            {ocr_text}
            """
            
            response = self.client.chat.completions.create(
                model=Config.OPENAI_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                response_format={"type": "json_object"}  # Ensure JSON response
            )
            
            analysis = response.choices[0].message.content.strip()
            
            # Parse JSON response
            try:
                parsed_analysis = json.loads(analysis)
                logger.info("Successfully analyzed text")
                return parsed_analysis
            except json.JSONDecodeError:
                logger.warning("Failed to parse JSON response, returning as text")
                return {"analysis": analysis}
                
        except Exception as e:
            logger.error(f"Error in text analysis: {str(e)}")
            raise Exception(f"Text analysis failed: {str(e)}")

class ImageProcessor:
    """Handles image preprocessing and validation."""
    
    @staticmethod
    def validate_and_prepare_image(image: Image.Image) -> Tuple[Image.Image, str]:
        """Validate and prepare image for processing."""
        try:
            # Check image format
            if hasattr(image, 'format') and image.format:
                format_ext = f".{image.format.lower()}"
                if format_ext not in Config.ALLOWED_FORMATS:
                    raise ValueError(f"Unsupported image format: {image.format}")
            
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
        self.processing_history = []
    
    def process_image(
        self,
        image: Image.Image,
        language_hint: str = "",
        analysis_language: str = "arabic",
        save_output: bool = True
    ) -> Dict[str, Any]:
        """Process image through OCR and analysis pipeline."""
        
        start_time = datetime.now()
        result = {
            "timestamp": start_time.isoformat(),
            "status": "processing",
            "ocr_text": "",
            "analysis": {},
            "error": None,
            "processing_time": 0
        }
        
        try:
            # Validate and prepare image
            logger.info("Starting image processing...")
            processed_image, temp_path = self.image_processor.validate_and_prepare_image(image)
            
            # Encode image
            base64_image = self.image_processor.encode_image_to_base64(temp_path)
            
            # Extract text
            logger.info("Extracting text from image...")
            ocr_text = self.ocr_processor.extract_text(base64_image, language_hint)
            result["ocr_text"] = ocr_text
            
            if not ocr_text.strip():
                result["status"] = "warning"
                result["error"] = "No text detected in the image"
                return result
            
            # Analyze text
            logger.info("Analyzing extracted text...")
            analysis = self.text_analyzer.analyze_text(ocr_text, analysis_language)
            result["analysis"] = analysis
            
            # Calculate processing time
            end_time = datetime.now()
            result["processing_time"] = (end_time - start_time).total_seconds()
            result["status"] = "success"
            
            # Save output if requested
            if save_output:
                self._save_output(result)
            
            # Add to history
            self.processing_history.append({
                "timestamp": result["timestamp"],
                "text_length": len(ocr_text),
                "status": result["status"]
            })
            
            logger.info(f"Processing completed in {result['processing_time']:.2f} seconds")
            return result
            
        except Exception as e:
            logger.error(f"Processing failed: {str(e)}")
            result["status"] = "error"
            result["error"] = str(e)
            result["processing_time"] = (datetime.now() - start_time).total_seconds()
            return result
    
    def _save_output(self, result: Dict[str, Any]) -> str:
        """Save processing result to file."""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = Config.OUTPUT_DIR / f"ocr_analysis_{timestamp}.json"
            
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
            
            logger.info(f"Output saved to {output_file}")
            return str(output_file)
            
        except Exception as e:
            logger.error(f"Failed to save output: {str(e)}")
            return ""
    
    def format_output(self, result: Dict[str, Any]) -> str:
        """Format result for display."""
        if result["status"] == "error":
            return f"❌ Error: {result['error']}"
        
        if result["status"] == "warning":
            return f"⚠️ Warning: {result['error']}"
        
        output_parts = []
        
        # OCR Text
        output_parts.append("📝 **EXTRACTED TEXT**")
        output_parts.append("-" * 50)
        output_parts.append(result["ocr_text"])
        output_parts.append("")
        
        # Analysis
        output_parts.append("🔍 **ANALYSIS**")
        output_parts.append("-" * 50)
        
        if isinstance(result["analysis"], dict):
            for key, value in result["analysis"].items():
                if isinstance(value, list):
                    output_parts.append(f"**{key.replace('_', ' ').title()}:**")
                    for item in value:
                        output_parts.append(f"  • {item}")
                elif isinstance(value, dict):
                    output_parts.append(f"**{key.replace('_', ' ').title()}:**")
                    for k, v in value.items():
                        output_parts.append(f"  • {k}: {v}")
                else:
                    output_parts.append(f"**{key.replace('_', ' ').title()}:** {value}")
                output_parts.append("")
        else:
            output_parts.append(str(result["analysis"]))
        
        # Processing info
        output_parts.append(f"⏱️ Processing time: {result['processing_time']:.2f} seconds")
        
        return "\n".join(output_parts)

def create_gradio_interface():
    """Create and configure Gradio interface."""
    
    # Initialize the main processor
    processor = InsightOCR()
    
    def process_wrapper(image, language_hint, analysis_language, save_output):
        """Wrapper function for Gradio interface."""
        if image is None:
            return "Please upload an image to process."
        
        result = processor.process_image(
            image,
            language_hint=language_hint,
            analysis_language=analysis_language,
            save_output=save_output
        )
        
        return processor.format_output(result)
    
    # Create interface
    with gr.Blocks(title="InsightOCR - Advanced OCR & Text Analysis") as demo:
        gr.Markdown("""
        # 🔍 InsightOCR - Advanced OCR & Text Analysis
        
        Upload an image containing text to extract and analyze it using AI.
        
        **Features:**
        - 📸 Multi-language OCR using Qwen2.5-VL
        - 🤖 Intelligent text analysis using GPT-4
        - 🌍 Support for multiple languages
        - 💾 Optional output saving
        """)
        
        with gr.Row():
            with gr.Column(scale=1):
                image_input = gr.Image(
                    type="pil",
                    label="Upload Image",
                    elem_id="image_upload"
                )
                
                with gr.Accordion("Advanced Options", open=False):
                    language_hint = gr.Textbox(
                        label="Language Hint (optional)",
                        placeholder="e.g., Arabic, English, Chinese",
                        value=""
                    )
                    
                    analysis_language = gr.Dropdown(
                        choices=["arabic", "english", "french", "spanish", "chinese"],
                        value="arabic",
                        label="Analysis Output Language"
                    )
                    
                    save_output = gr.Checkbox(
                        label="Save output to file",
                        value=True
                    )
                
                process_btn = gr.Button("🚀 Process Image", variant="primary")
                
                gr.Examples(
                    examples=[
                        ["examples/arabic_text.jpg", "Arabic", "arabic", True],
                        ["examples/english_doc.png", "English", "english", True],
                    ],
                    inputs=[image_input, language_hint, analysis_language, save_output],
                    label="Example Images"
                )
            
            with gr.Column(scale=2):
                output_text = gr.Textbox(
                    label="Results",
                    lines=20,
                    max_lines=30,
                    elem_id="output_display"
                )
        
        # Event handlers
        process_btn.click(
            fn=process_wrapper,
            inputs=[image_input, language_hint, analysis_language, save_output],
            outputs=output_text
        )
        
        # Footer
        gr.Markdown("""
        ---
        **Note:** Your API keys are kept secure and are never transmitted beyond this application.
        
        **Supported formats:** JPG, PNG, GIF, BMP, WebP
        """)
    
    return demo

# Create CSS for better styling
custom_css = """
#image_upload {
    border: 2px dashed #ccc;
    border-radius: 10px;
    padding: 20px;
}

#output_display {
    font-family: 'Courier New', monospace;
    background-color: #f5f5f5;
    border-radius: 5px;
}

.gradio-button-primary {
    background-color: #007bff !important;
}
"""

if __name__ == "__main__":
    # Create and launch the interface
    demo = create_gradio_interface()
    
    # Check for environment variables for Gradio config
    share = os.getenv("GRADIO_SHARE", "true").lower() == "true"
    server_port = int(os.getenv("GRADIO_SERVER_PORT", "7860"))
    server_name = os.getenv("GRADIO_SERVER_NAME", "0.0.0.0")
    
    print(f"🌐 Starting Gradio interface...")
    print(f"   - Share: {share}")
    print(f"   - Server: {server_name}:{server_port}")
    print("-" * 50)
    
    demo.launch(
        share=share,
        server_name=server_name,
        server_port=server_port,
        show_error=True
    )
