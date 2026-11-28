"""Forms for account authentication and HQ OTP verification."""

from django import forms


class OTPTokenForm(forms.Form):
    """Validate a six-digit authenticator token."""

    token = forms.RegexField(
        regex=r"^\d{6}$",
        max_length=6,
        min_length=6,
        label="Authenticator code",
        widget=forms.TextInput(
            attrs={
                "autocomplete": "one-time-code",
                "inputmode": "numeric",
                "pattern": "[0-9]{6}",
            }
        ),
    )
