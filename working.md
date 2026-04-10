# How DevMind Works

DevMind is an AI-powered coding assistant that runs in your terminal. It helps you understand, modify, and generate code within your project using large language models via OpenRouter.

## Core Components

1. **Configuration (`devmind/config.py`)**  
   - Handles loading/saving user settings (API key, default model)  
   - Checks if initial setup is complete  

2. **Project Scanning (`devmind/context.py`)**  
   - `scan_project()`: Indexes all files in the current directory (respecting .gitignore patterns)  
   - `detect_project_type()`: Identifies project language/framework (Python, JS, etc.)  
   - `build_context()`: Relevant file snippets are retrieved based on user query to provide context to the LLM  

3. **Model Interaction (`devmind/model.py`)**  
   - `build_messages()`: Constructs the conversation history and system prompts for the LLM  
   - `stream_response()`: Streams tokens from the OpenRouter API using httpx  

4. **Code Editing (`devmind/editor.py`)**  
   - Parses LLM responses for special markers: `<<<EDIT>>>`, `<<<NEWFILE>>>`, `<<<DIFF>>>`, `<<<CONTENT>>>`, `