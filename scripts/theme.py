"""Colour tokens for the profile SVGs: a pixel-art lake scene with flat, slightly muted colours.
Deep green-black base; leaf green leads, with gold, brick and sky accents; bone-white text.
Light mode is daylight on parchment (its own palette, not an inversion)."""

NAME = "Profile"

PALETTE = {
    "dark": dict(
        bg="#0F1A12", panel="#172419", tile="#0B130D", ink="#F2EAD3", body="#D5CCB3", muted="#A79F88",
        line="#3A4A35", dim="#2C3B2A", outer="#E9DFC4",
        a1="#84B84C", a2="#E2B341", a3="#D0643F", a4="#73ACD9",   # leaf, gold, brick, sky
        role="#84B84C", open="#E2B341", arrow="#E2B341",
    ),
    "light": dict(
        bg="#F2EAD6", panel="#FBF6EA", tile="#EFE6D0", ink="#1C2A18", body="#36432F", muted="#5A6352",
        line="#CFC4A6", dim="#DCD1B4", outer="#1C2A18",
        a1="#3F7020", a2="#8C6400", a3="#A63B22", a4="#2B6592",
        role="#3F7020", open="#A63B22", arrow="#8C6400",
    ),
}

SCENE = {
    "dark": dict(sky=["#101C22", "#14262A", "#1A3230", "#23403A"], orb="#E9DFC4", star="#CFC6AC",
                 hill_far="#1D3324", hill_near="#15281B", tree="#0E1D13", water="#12303A", ripple="#4E8FA6",
                 cloud="#2A3D3F", reflect="#E9DFC4", night=True,
                 body_hi="#D9A57A", body_lo="#6FA3B3", head_a="#D0643F", head_b="#0B130D", trail="#A9D2E0",
                 lower_hi="#E2B341", lower_lo="#A08A45"),
    "light": dict(sky=["#8EC5E8", "#A9D4EE", "#C4E2F2", "#DCEFF7"], orb="#F2C94C", star="#FFFFFF",
                  hill_far="#8DBA6A", hill_near="#5E9443", tree="#3F7030", water="#4F93C4", ripple="#DCEFF7",
                  cloud="#FFFFFF", reflect="#F2C94C", night=False,
                  body_hi="#B9774A", body_lo="#2C5F86", head_a="#A63B22", head_b="#1C2A18", trail="#FFFFFF",
                  lower_hi="#F2C94C", lower_lo="#B79A3C"),
}

# Contribution-graph colours used by .github/workflows/snake.yml (kept here for reference).
SNAKE = {"dark": ("#E2B341", ["#1A2418", "#2E4A22", "#4F7A30", "#84B84C", "#BEDC8E"]),
         "light": ("#A63B22", ["#EAE2CC", "#C5D9A8", "#8DB866", "#5A8E34", "#3F7020"])}
