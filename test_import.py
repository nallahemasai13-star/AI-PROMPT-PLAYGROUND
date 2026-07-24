import os
import sys

print("Current Working Directory:", os.getcwd())
try:
    import styles
    print("Styles file location:", styles.__file__)
    print("Available functions:", dir(styles))
    from styles import get_custom_css
    print("SUCCESS: get_custom_css found!")
except Exception as e:
    print("FAILED:", type(e).__name__, "-", e)
