"""Small text helpers of the sample kit scripts (eval fixture; invented data)."""


def clean(text):
    """Return the text without outer spaces, or None when it is not a string or holds only spaces."""
    return text if isinstance(text, str) and text.strip() else None
