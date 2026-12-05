"""Downloads the OpenCLIP weights during setup so first app launch is less surprising."""
from classifiers import openclip
if __name__ == '__main__':
    print('[AI] Loading OpenCLIP weights (first time may download model files)...', flush=True)
    openclip()
    print('[AI] OpenCLIP model loaded successfully.', flush=True)
