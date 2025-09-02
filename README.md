# 🎤 Voice-First CRM

A proof-of-concept project that allows sales representatives to update CRM records using just their voice. This application demonstrates the power of combining speech recognition, large language models, and modern web interfaces for a hands-free CRM experience.

## 🚀 Features

- **Voice Input**: Record voice commands using your microphone
- **AI Processing**: DeepSeek-R1 1.5B model processes natural language into structured actions
- **CRM Operations**: Update lead statuses, add notes, and manage customer relationships
- **Real-time Dashboard**: View lead statuses, counts, and activity logs
- **Offline Speech Recognition**: Vosk provides reliable speech-to-text without internet dependency
- **Modern UI**: Beautiful Streamlit interface with responsive design

## 🏗️ Architecture

```
Voice Input → Vosk (STT) → DeepSeek-R1 (LLM) → JSON Parsing → Database Update → UI Refresh
```

### Components

- **Speech Recognition**: Vosk offline speech-to-text engine
- **Language Model**: DeepSeek-R1 1.5B via Ollama
- **Web Interface**: Streamlit application
- **Database**: SQLite with leads table
- **AI Processing**: Structured JSON parsing for CRM actions

## 📋 Prerequisites

### System Requirements
- Python 3.8+
- Microphone access
- Linux/macOS/Windows

### Software Dependencies
- [Ollama](https://ollama.ai/) - For running the DeepSeek-R1 model
- [Vosk](https://alphacephei.com/vosk/) - Offline speech recognition

## 🛠️ Installation

### 1. Clone the Repository
```bash
git clone <repository-url>
cd "Voice-first CRM"
```

### 2. Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 3. Install Ollama
Follow the [official installation guide](https://ollama.ai/download) for your platform.

### 4. Download DeepSeek-R1 Model
```bash
ollama pull deepseek-r1:1.5b
```

### 5. Download Vosk Model (Optional)
For better speech recognition, download a Vosk model:
```bash
# Download a small English model
wget https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.tar.gz
tar -xzf vosk-model-small-en-us-0.15.tar.gz
```

## 🚀 Quick Start

### 1. Initialize Database
```bash
python init_db.py
```

### 2. Start Ollama Service
```bash
ollama serve
```

### 3. Run the Application
```bash
streamlit run app.py
```

The application will open in your browser at `http://localhost:8501`

## 📖 Usage

### Voice Commands

The system understands natural language commands like:

- **Status Updates**: "Update John Smith status to qualified"
- **Note Addition**: "Add note to Sarah Johnson about budget approval"
- **Combined Actions**: "Change Mike Chen to proposal and add note about technical review"

### Supported Actions

- `update_status`: Change lead status
- `add_note`: Add a note to a lead
- `update_status_and_note`: Do both actions simultaneously

### Valid Statuses

- New
- Qualified
- Proposal
- Negotiation
- Closed Won
- Closed Lost

### Example Workflow

1. **Click the microphone button** 🎤
2. **Speak your command**: "Update John Smith to qualified and add note about budget approval"
3. **Review transcription** 📝
4. **Process with AI** 🤖
5. **Execute the action** ✅
6. **View results** in the dashboard

## 🔧 Configuration

### Environment Variables
```bash
# Ollama configuration
OLLAMA_BASE_URL=http://localhost:11434

# Database configuration
CRM_DB_PATH=crm.db

# Speech recognition
VOSK_MODEL_PATH=vosk-model-small-en-us-0.15
```

### Customizing the LLM Prompt
Edit the prompt in `ollama_client.py` to modify how the AI interprets voice commands:

```python
prompt = f"""
You are a CRM assistant. Parse the following voice command and return a JSON response with the action to take.

Voice command: "{transcript}"

# ... rest of prompt
"""
```

## 🧪 Testing

### Without Microphone
Use the text input field to test the AI processing without voice recording.

### Test Data
The application includes sample leads for testing:
- John Smith (New)
- Sarah Johnson (Qualified)
- Mike Chen (Proposal)
- Lisa Rodriguez (Negotiation)
- David Kim (Closed Won)
- Emma Wilson (New)
- Alex Thompson (Qualified)
- Maria Garcia (Proposal)

## 🐛 Troubleshooting

### Common Issues

#### 1. Ollama Service Not Running
```bash
# Check if Ollama is running
curl http://localhost:11434/api/tags

# Start Ollama service
ollama serve
```

#### 2. Model Not Found
```bash
# List available models
ollama list

# Pull the required model
ollama pull deepseek-r1:1.5b
```

#### 3. Speech Recognition Issues
- Ensure microphone permissions are granted
- Check if Vosk model is downloaded
- Try using text input as fallback

#### 4. Database Errors
```bash
# Reinitialize database
python init_db.py
```

### Debug Mode
Enable debug logging by modifying the application code or checking the activity logs tab.

## 📁 Project Structure

```
Voice-first CRM/
├── app.py                 # Main Streamlit application
├── speech_recognition.py  # Vosk speech recognition module
├── ollama_client.py      # Ollama API client
├── database.py           # SQLite database operations
├── init_db.py            # Database initialization script
├── requirements.txt      # Python dependencies
├── README.md            # This file
└── crm.db               # SQLite database (created after init)
```

## 🔒 Security Considerations

- **Local Processing**: All speech recognition and AI processing happens locally
- **Database**: SQLite database with no external connections
- **No API Keys**: No external API keys required
- **Offline Capable**: Works without internet connection

## 🚧 Limitations

- **Speech Recognition**: Accuracy depends on microphone quality and Vosk model
- **Model Size**: DeepSeek-R1 1.5B is a smaller model, may have limitations
- **Language**: Currently optimized for English
- **Hardware**: Requires microphone and sufficient processing power

## 🔮 Future Enhancements

- **Multi-language Support**: Add support for other languages
- **Advanced CRM Features**: Contact management, deal tracking, reporting
- **Cloud Integration**: Connect to external CRM systems
- **Voice Synthesis**: Audio feedback for actions
- **Mobile App**: Native mobile application
- **Team Collaboration**: Multi-user support with permissions

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- [Vosk](https://alphacephei.com/vosk/) - Offline speech recognition
- [DeepSeek](https://www.deepseek.com/) - Large language model
- [Ollama](https://ollama.ai/) - Local LLM serving
- [Streamlit](https://streamlit.io/) - Web application framework

## 📞 Support

For issues and questions:
1. Check the troubleshooting section
2. Review the activity logs in the application
3. Open an issue on GitHub
4. Check the documentation

---

**Happy Voice-First CRM-ing! 🎤✨**
