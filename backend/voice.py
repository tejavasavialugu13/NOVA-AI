"""
NOVA AI 2.0
File: backend/voice.py

Voice configuration:
- Browser speech recognition
- Browser speech synthesis
- Multilingual voice support
- Language and locale selection
- Voice input/output controls
"""

from backend import config

logger = config.logger

VOICE_LANGUAGES = {
    "en": {
        "name": "English",
        "locale": "en-IN",
    },
    "te": {
        "name": "Telugu",
        "locale": "te-IN",
    },
    "hi": {
        "name": "Hindi",
        "locale": "hi-IN",
    },
    "ta": {
        "name": "Tamil",
        "locale": "ta-IN",
    },
    "kn": {
        "name": "Kannada",
        "locale": "kn-IN",
    },
    "ml": {
        "name": "Malayalam",
        "locale": "ml-IN",
    },
}


def get_supported_voice_languages():
    """Return supported voice languages."""
    return [
        {
            "code": code,
            "name": details["name"],
            "locale": details["locale"],
        }
        for code, details in VOICE_LANGUAGES.items()
    ]


def get_voice_locale(language="auto"):
    """Resolve a language code to its speech locale."""
    if not isinstance(language, str):
        language = "auto"

    language = language.strip().lower()

    if language in ("", "auto"):
        return getattr(
            config,
            "DEFAULT_VOICE_LOCALE",
            "en-IN",
        )

    if language in VOICE_LANGUAGES:
        return VOICE_LANGUAGES[language]["locale"]

    if language in config.SUPPORTED_LANGUAGES:
        details = config.SUPPORTED_LANGUAGES[language]

        if isinstance(details, dict):
            return details.get(
                "locale",
                getattr(config, "DEFAULT_VOICE_LOCALE", "en-IN"),
            )

    if "-" in language:
        return language

    return getattr(config, "DEFAULT_VOICE_LOCALE", "en-IN")


def get_language_name(language="auto"):
    """Return the display name of a supported language."""
    if not isinstance(language, str):
        return "Auto"

    language = language.strip().lower()

    if language in ("", "auto"):
        return "Auto Detect"

    if language in VOICE_LANGUAGES:
        return VOICE_LANGUAGES[language]["name"]

    details = config.SUPPORTED_LANGUAGES.get(language)

    if isinstance(details, dict):
        return details.get("name", language.upper())

    return language.upper()


def is_voice_enabled():
    """Check whether voice features are enabled."""
    return bool(getattr(config, "VOICE_ENABLED", True))


def is_voice_input_enabled():
    """Check whether voice input is enabled."""
    return (
        is_voice_enabled()
        and bool(getattr(config, "VOICE_INPUT_ENABLED", True))
    )


def is_voice_output_enabled():
    """Check whether voice output is enabled."""
    return (
        is_voice_enabled()
        and bool(getattr(config, "VOICE_OUTPUT_ENABLED", True))
    )


def get_voice_status():
    """Return the current voice feature status."""
    return {
        "enabled": is_voice_enabled(),
        "input_enabled": is_voice_input_enabled(),
        "output_enabled": is_voice_output_enabled(),
        "auto_speak": bool(
            getattr(config, "VOICE_AUTO_SPEAK", False)
        ),
        "default_locale": getattr(
            config,
            "DEFAULT_VOICE_LOCALE",
            "en-IN",
        ),
        "languages": get_supported_voice_languages(),
        "provider": "Browser Web Speech API",
    }


def validate_voice_request(data):
    """Validate voice-related settings from an API request."""
    if not isinstance(data, dict):
        return False, "Invalid voice request."

    language = data.get("language", "auto")

    if not isinstance(language, str):
        return False, "Language must be text."

    language = language.strip().lower()

    supported = set(VOICE_LANGUAGES)
    supported.add("auto")

    if language not in supported:
        return False, "Unsupported voice language."

    action = data.get("action")

    if action is not None:
        if not isinstance(action, str):
            return False, "Invalid voice action."

        if action not in ("input", "output", "status"):
            return False, "Unsupported voice action."

    return True, {
        "language": language,
        "locale": get_voice_locale(language),
        "language_name": get_language_name(language),
        "action": action or "status",
    }


def get_browser_voice_config(language="auto"):
    """Return browser voice configuration."""
    locale = get_voice_locale(language)

    return {
        "provider": "browser",
        "api": "Web Speech API",
        "language": language,
        "locale": locale,
        "recognition": is_voice_input_enabled(),
        "synthesis": is_voice_output_enabled(),
        "auto_speak": bool(
            getattr(config, "VOICE_AUTO_SPEAK", False)
        ),
    }


def get_voice_input_config(language="auto"):
    """Return speech recognition configuration."""
    return {
        "enabled": is_voice_input_enabled(),
        "provider": "browser",
        "api": "SpeechRecognition",
        "language": language,
        "locale": get_voice_locale(language),
        "continuous": False,
        "interim_results": True,
    }


def get_voice_output_config(language="auto"):
    """Return speech synthesis configuration."""
    return {
        "enabled": is_voice_output_enabled(),
        "provider": "browser",
        "api": "speechSynthesis",
        "language": language,
        "locale": get_voice_locale(language),
        "auto_speak": bool(
            getattr(config, "VOICE_AUTO_SPEAK", False)
        ),
        "rate": 1.0,
        "pitch": 1.0,
        "volume": 1.0,
    }


def validate_speech_text(text):
    """Validate text before sending it to speech synthesis."""
    if not isinstance(text, str):
        return False, "Speech text must be a string."

    text = text.strip()

    if not text:
        return False, "Speech text cannot be empty."

    if len(text) > 20000:
        return False, "Speech text is too long."

    return True, text


logger.info("NOVA voice configuration loaded.")
