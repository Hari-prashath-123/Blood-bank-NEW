#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys


def main():
    """Run administrative tasks."""
    # Allow forcing a preferred templates directory (helps pick correct base.html)
    # This can be set externally, but default to the inventory app templates folder.
    here = os.path.dirname(os.path.abspath(__file__))
    preferred_templates = os.path.join(here, 'inventory', 'templates')
    os.environ.setdefault('PREFERRED_TEMPLATES_DIR', preferred_templates)
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bloodbank_system.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
