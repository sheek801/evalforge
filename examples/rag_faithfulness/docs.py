"""A tiny fictional knowledge base for a fictional product, "Nimbus" cloud
storage. Small and self-contained on purpose: this example should run in
under a second with zero network calls and zero API keys."""

from __future__ import annotations

DOCUMENTS: list[dict[str, str]] = [
    {
        "id": "storage-limit",
        "text": (
            "Nimbus Free tier includes 15 GB of storage per account. "
            "Paid Nimbus Pro plans include 2 TB of storage per account."
        ),
    },
    {
        "id": "refund-policy",
        "text": (
            "Nimbus offers a full refund within 30 days of purchase for any paid plan, "
            "no questions asked."
        ),
    },
    {
        "id": "file-types",
        "text": (
            "Nimbus supports uploading any file type up to 5 GB per file, "
            "including video, audio, and archive formats."
        ),
    },
    {
        "id": "support-hours",
        "text": (
            "Nimbus customer support is available Monday through Friday, "
            "9 AM to 6 PM Eastern Time, via email and live chat."
        ),
    },
    {
        "id": "encryption",
        "text": (
            "All files uploaded to Nimbus are encrypted at rest using AES-256 "
            "and in transit using TLS 1.3."
        ),
    },
    {
        "id": "api-rate-limit",
        "text": (
            "The Nimbus API enforces a rate limit of 100 requests per minute per API key "
            "on the Free tier and 1000 requests per minute on the Pro tier."
        ),
    },
    {
        "id": "pricing",
        "text": (
            "Nimbus Pro costs $9.99 per month or $99 per year, billed in USD. "
            "Enterprise pricing is custom and requires contacting sales."
        ),
    },
    {
        "id": "data-retention",
        "text": (
            "After a Nimbus account is cancelled, files are retained for 90 days "
            "before permanent deletion, giving users time to reactivate and recover data."
        ),
    },
]
