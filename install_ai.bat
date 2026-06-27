@echo off
echo Installing AI try-on dependencies...
pip install gradio_client huggingface_hub
echo Done! Now restart the backend:
echo python -m uvicorn main:app --reload --port 8000
pause
