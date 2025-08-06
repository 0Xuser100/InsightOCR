# 🚀 InsightOCR Startup Guide

## Quick Start

### Option 1: Run Improved Version (Recommended)
```bash
python main.py
```

### Option 2: Run Original Version
```bash
python app.py
```

### Option 3: Use Run Script
```bash
# Run improved version (default)
python run.py

# Run original version
python run.py original

# Run improved version explicitly
python run.py improved
```

### Option 4: Use Batch Files (Windows)
- Double-click `run_improved.bat` for the improved version
- Double-click `run_original.bat` for the original version

## 📋 Prerequisites

1. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Set Up API Keys**
   - Your `.env` file is already configured with API keys
   - If you need to update them, edit the `.env` file

## 🌐 Accessing the Application

Once the application starts, you'll see output like:
```
🌐 Starting Gradio interface...
   - Share: True
   - Server: 0.0.0.0:7860
```

### Access Methods:

1. **Local Access**: 
   - Open browser to: `http://localhost:7860`

2. **Network Access**:
   - Other devices on your network: `http://YOUR_IP:7860`
   - Find your IP with: `ipconfig` (Windows) or `ifconfig` (Linux/Mac)

3. **Public Share Link**:
   - When `share=True`, Gradio provides a public URL like:
   - `https://xxxxx.gradio.live`
   - This link works from anywhere on the internet
   - Valid for 72 hours

## 🔧 Configuration Options

### Change Port
Edit `.env` file:
```env
GRADIO_SERVER_PORT=8080  # Change to desired port
```

### Disable Public Sharing
Edit `.env` file:
```env
GRADIO_SHARE=false
```

### Change Server Binding
Edit `.env` file:
```env
GRADIO_SERVER_NAME=127.0.0.1  # Local only
```

## 📊 Feature Comparison

| Feature | Original (app.py) | Improved (main.py) |
|---------|------------------|-------------------|
| Basic OCR | ✅ | ✅ |
| Text Analysis | ✅ | ✅ |
| Error Handling | Basic | Advanced |
| Image Validation | ❌ | ✅ |
| Caching | ❌ | ✅ |
| Rate Limiting | ❌ | ✅ |
| Logging | ❌ | ✅ |
| Processing History | ❌ | ✅ |
| Multiple Languages | Limited | Extended |
| Output Formats | Basic | Structured JSON |
| UI Options | Basic | Advanced |

## 🔍 Troubleshooting

### Port Already in Use
```
Error: [Errno 10048] Only one usage of each socket address
```
**Solution**: Change port in `.env` file or kill the process using the port

### API Key Errors
```
EnvironmentError: HF_TOKEN and OPENAI_API_KEY must be set
```
**Solution**: Check your `.env` file has valid API keys

### Module Not Found
```
ModuleNotFoundError: No module named 'gradio'
```
**Solution**: Install requirements: `pip install -r requirements.txt`

### Memory Issues with Large Images
**Solution**: The improved version automatically resizes large images

## 💡 Tips

1. **First Time Setup**:
   ```bash
   pip install -r requirements.txt
   python main.py
   ```

2. **Testing Both Versions**:
   - Run original on port 7860: `python app.py`
   - Change port in `.env` to 7861
   - Run improved: `python main.py`
   - Compare side-by-side!

3. **Production Deployment**:
   - Use improved version (`main.py`)
   - Set `GRADIO_SHARE=false` for security
   - Use a reverse proxy (nginx) for public access
   - Enable HTTPS

## 📁 Output Locations

- **Processed Results**: `outputs/` directory
- **Logs**: `logs/insightocr.log`
- **Cache**: `cache/` directory
- **Temp Files**: `temp/` directory

## 🛠️ Development Mode

For development with auto-reload:
```bash
# Install development dependencies
pip install watchdog

# Run with auto-reload
python -m watchdog main.py
```

## 📞 Support

- Check logs in `logs/insightocr.log` for detailed error information
- Original version issues: Check console output
- Improved version: Check both console and log files

---

**Quick Commands Summary:**
```bash
# Run improved version (recommended)
python main.py

# Run original version
python app.py

# Windows users - just double-click:
run_improved.bat  # For improved version
run_original.bat  # For original version
```
