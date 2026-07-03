"""Five short newswire-style articles, each with a reference one-sentence
summary, used to eval two summarizers with very different failure modes."""

from __future__ import annotations

ARTICLES: list[dict[str, str]] = [
    {
        "id": "quarterly-earnings",
        "text": (
            "Acme Robotics reported quarterly revenue of $340 million, up 18% year over year, "
            "driven by strong demand for its warehouse automation systems. The company also "
            "announced plans to open a new manufacturing facility in Ohio next year, which is "
            "expected to create 500 jobs. Shares rose 6% in after-hours trading following the "
            "announcement."
        ),
        "reference_summary": (
            "Acme Robotics reported $340 million in quarterly revenue, up 18% year over year."
        ),
    },
    {
        "id": "product-launch",
        "text": (
            "Bluewave Software unveiled its new project management tool, Bluewave Flow, at a "
            "launch event on Tuesday. The tool integrates directly with calendar apps and uses "
            "automated scheduling to reduce meeting conflicts. Bluewave Flow will be available "
            "in beta starting next month, with a general release planned for early next year."
        ),
        "reference_summary": "Bluewave Software launched a new project management tool called Bluewave Flow.",
    },
    {
        "id": "research-study",
        "text": (
            "A new study from the University of Lakeside found that employees who took short "
            "walking breaks every two hours reported a 23% increase in self-rated focus compared "
            "to those who did not. The study followed 400 office workers over eight weeks. "
            "Researchers say the findings support workplace policies that encourage regular movement."
        ),
        "reference_summary": (
            "A study found that regular walking breaks improved employees' self-rated focus by 23%."
        ),
    },
    {
        "id": "merger-announcement",
        "text": (
            "Harborlight Media announced it will acquire streaming platform Vantix for $1.2 billion "
            "in an all-stock deal. The acquisition is expected to close in the second quarter, "
            "pending regulatory approval. Harborlight said the deal will expand its content library "
            "and add 40 million subscribers to its platform."
        ),
        "reference_summary": "Harborlight Media is acquiring streaming platform Vantix for $1.2 billion.",
    },
    {
        "id": "policy-change",
        "text": (
            "The city council voted 7-2 on Wednesday to approve a new zoning ordinance that allows "
            "accessory dwelling units on single-family lots citywide. Supporters say the change will "
            "help address the housing shortage, while opponents raised concerns about neighborhood "
            "density. The ordinance takes effect in 60 days."
        ),
        "reference_summary": (
            "The city council approved a zoning ordinance allowing accessory dwelling units citywide."
        ),
    },
]
