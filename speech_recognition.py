#!/usr/bin/env python3
"""
Browser-based audio recording module for Voice-first CRM
Uses Streamlit's audio_input component for microphone input
"""

import streamlit as st
import random
import tempfile
import os
import requests
import json
from typing import Tuple, Optional

# For testing without microphone
def get_test_transcript():
    """Return a test transcript for development/testing"""
    test_transcripts = [
        "Update John Smith status to qualified and add note about budget approval",
        "Change Sarah Johnson status to proposal and note that technical review is complete",
        "Add note to Mike Chen about follow-up call scheduled for next week",
        "Update Lisa Rodriguez status to negotiation and add note about contract terms discussion",
        "Mark David Kim as closed won with note about deal closure"
    ]
    return random.choice(test_transcripts)

def transcribe_audio_with_faster_whisper(audio_file_path: str) -> Tuple[Optional[str], Optional[str]]:
    """Transcribe audio using faster-whisper (local, no API key needed)"""
    try:
        # Try to import faster-whisper
        try:
            from faster_whisper import WhisperModel
        except ImportError:
            return None, "faster-whisper not installed. Run: pip install faster-whisper"
        
        # Show progress
        st.info("🎯 Transcribing audio with Faster-Whisper...")
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        # Load model (downloads automatically on first use)
        status_text.text("Loading Whisper model...")
        progress_bar.progress(20)
        
        # Use base model for good balance of speed and accuracy
        model = WhisperModel("base", device="cpu", compute_type="int8")
        
        status_text.text("Transcribing audio...")
        progress_bar.progress(50)
        
        # Transcribe audio
        segments, info = model.transcribe(audio_file_path, beam_size=5)
        
        status_text.text("Processing transcription...")
        progress_bar.progress(80)
        
        # Combine all segments
        transcript = " ".join([segment.text for segment in segments]).strip()
        
        progress_bar.progress(100)
        status_text.text("Transcription complete!")
        
        # Clean up progress indicators
        progress_bar.empty()
        status_text.empty()
        
        return transcript, None
        
    except Exception as e:
        return None, f"Faster-whisper transcription error: {e}"

def transcribe_audio_automatic(audio_file_path: str) -> Tuple[Optional[str], Optional[str]]:
    """Automatically transcribe audio using the best available method"""
    st.info("🎯 Transcribing audio automatically...")
    
    # Try faster-whisper (local, no API key)
    transcript, error = transcribe_audio_with_faster_whisper(audio_file_path)
    if transcript:
        return transcript, None
    
    # If faster-whisper fails, return error
    return None, f"Automatic transcription failed: {error}"

def transcribe_audio_with_whisper(audio_file_path: str) -> Tuple[Optional[str], Optional[str]]:
    """Transcribe audio using OpenAI Whisper (requires API key)"""
    try:
        # This would require OpenAI API key and openai library
        # For now, return an error
        return None, "Whisper transcription requires OpenAI API key. Please use Text Input section."
        
    except Exception as e:
        return None, f"Whisper transcription error: {e}"

class VoiceRecorder:
    def __init__(self):
        """Initialize the voice recorder"""
        st.info("🎤 Voice recording is now available using your browser's microphone!")
    
    def record_audio(self, duration=5):
        """Record audio using browser microphone"""
        st.info(f"🎤 Click the microphone button below to record for {duration} seconds")
        return None, None
    
    def cleanup(self):
        """Clean up resources"""
        pass

def record_voice_with_browser():
    """Record voice using browser's microphone capabilities with st.audio_input"""
    st.subheader("🎤 Voice Recording")
    
    # Check if browser supports audio recording
    st.info("🎤 Click the microphone button below to record your voice command")
    st.info("💡 If voice recording doesn't work, use the Text Input section below")
    
    # Audio input component
    audio_value = st.audio_input("Record a voice message", key="voice_recorder")
    
    if audio_value:
        try:
            # Display the recorded audio
            st.audio(audio_value)
            
            # Save audio file temporarily
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as temp_file:
                # Read bytes from the uploaded file
                audio_bytes = audio_value.read()
                temp_file.write(audio_bytes)
                temp_file_path = temp_file.name
            
            st.success("✅ Audio recorded successfully!")
            
            # Try to transcribe the audio automatically
            transcript, error = transcribe_audio_automatic(temp_file_path)
            
            if transcript:
                st.success(f"🎯 Automatic transcription: '{transcript}'")
                st.info("🎯 Now click '🤖 Parse Action with AI' to process your command")
                return temp_file_path, transcript
            else:
                st.warning(f"⚠️ Automatic transcription failed: {error}")
                
                # Offer manual transcription as fallback
                st.info("💡 Would you like to manually transcribe the audio?")
                if st.button("📝 Manual Transcription", key="manual_fallback"):
                    manual_transcript = st.text_input(
                        "Type what you said:",
                        placeholder="e.g., Update John Smith status to qualified",
                        key="manual_fallback_input"
                    )
                    
                    if manual_transcript and st.button("✅ Confirm Manual Transcription", key="confirm_manual"):
                        st.success(f"🎯 Manual transcription: '{manual_transcript}'")
                        st.info("🎯 Now click '🤖 Parse Action with AI' to process your command")
                        return temp_file_path, manual_transcript.strip()
                
                st.info("💡 Or use the Text Input section below instead")
                return temp_file_path, None
            
        except Exception as e:
            st.error(f"❌ Error processing audio: {e}")
            st.warning("💡 Try using the Text Input section below instead")
            return None, f"Audio processing failed: {e}"
    
    # Show helpful message when no audio is recorded
    if audio_value is None:
        st.info("🎤 No audio recorded yet. Click the microphone button to start recording.")
    
    return None, None
