# OCR and Insight Generator

This is a Gradio app that allows users to upload an image containing printed or handwritten text. It uses:

- **Qwen2.5-VL-7B-Instruct** (via Hugging Face) to extract text from the image
- **GPT-4.1-mini** (via OpenAI) to analyze the extracted text and return structured insights in Arabic

## Usage

1. Add your `.env` file with:
   ```
   HF_TOKEN=your_huggingface_token
   OPENAI_API_KEY=your_openai_key
   ```

2. Run locally with:
   ```
   python app.py
   ```

3. Or deploy to Hugging Face Spaces.

## Deploying to Hugging Face Spaces

- Create a new Space (SDK: Gradio)
- Push this repo (with `app.py`, `requirements.txt`, and `README.md`)
