from django import forms

from .models import DemoLead

_INP = (
    "mt-2 w-full rounded-xl border border-slate-700/90 bg-slate-950/80 px-4 py-3 "
    "text-sm text-white placeholder:text-slate-600 outline-none transition "
    "focus:border-cyan-500/50 focus:ring-1 focus:ring-cyan-500/30"
)


class BookDemoForm(forms.ModelForm):
    team_size = forms.ChoiceField(
        required=False,
        choices=[
            ("", "Team size (optional)"),
            ("1-10", "1–10 traders"),
            ("11-50", "11–50 traders"),
            ("51-200", "51–200 traders"),
            ("200+", "200+ traders"),
        ],
        widget=forms.Select(attrs={"class": _INP + " cursor-pointer"}),
    )

    class Meta:
        model = DemoLead
        fields = ("full_name", "email", "company", "phone", "team_size", "message")
        widgets = {
            "full_name": forms.TextInput(
                attrs={
                    "class": _INP,
                    "placeholder": "Jane Smith",
                    "autocomplete": "name",
                }
            ),
            "email": forms.EmailInput(
                attrs={
                    "class": _INP,
                    "placeholder": "jane@yourfirm.com",
                    "autocomplete": "email",
                }
            ),
            "company": forms.TextInput(
                attrs={
                    "class": _INP,
                    "placeholder": "Apex Prop Partners",
                    "autocomplete": "organization",
                }
            ),
            "phone": forms.TextInput(
                attrs={
                    "class": _INP,
                    "placeholder": "+1 (optional)",
                    "autocomplete": "tel",
                }
            ),
            "message": forms.Textarea(
                attrs={
                    "class": _INP + " min-h-[120px] resize-y",
                    "placeholder": "What are you looking to solve? (optional)",
                    "rows": 4,
                }
            ),
        }
