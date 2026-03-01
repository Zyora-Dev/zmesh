# ZMESH Connector Agent

Share your GPU and earn with ZMESH.

## Quick Start (Recommended)

### macOS
1. Extract the zip file
2. Double-click `Start ZMESH Connector.command`
3. Enter your API key when prompted (get it from the dashboard)
4. Done! The agent will run and connect to ZMESH.

### Windows
1. Extract the zip file
2. Double-click `Start ZMESH Connector.bat`
3. Enter your API key when prompted
4. Done!

### Linux
1. Extract the zip file
2. Open terminal in the folder
3. Run: `chmod +x "Start ZMESH Connector.sh" && ./Start\ ZMESH\ Connector.sh`
4. Enter your API key when prompted
5. Done!

## Manual Setup

```bash
# Navigate to extracted folder
cd provider-app

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate  # macOS/Linux
# OR .venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Set API key
export ZMESH_API_KEY="your_api_key_here"

# Run
python main.py
```

## Requirements

- Python 3.10+
- NVIDIA GPU with CUDA (for NVIDIA cards) or AMD/Apple Silicon
- macOS 12+, Windows 10+, or Ubuntu 20.04+

## Support

Visit https://mesh.zyoralabs.com for help and documentation.
