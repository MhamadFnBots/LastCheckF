from pathlib import Path
from PIL import Image
from locker_gen import render_raika_style
from cosmetic import FortniteCosmetic as CosmeticItem

FAKE_USER = {
    "ID": 0,
    "username": "Preview",
    "gradient_type": 3,
    "epic_badge_active": False,
    "epic_badge": False,
    "alpha_tester_3_badge_active": False,
    "alpha_tester_3_badge": False,
    "alpha_tester_2_badge_active": False,
    "alpha_tester_2_badge": False,
    "alpha_tester_1_badge_active": False,
    "alpha_tester_1_badge": False,
}

SKINS = [
    {"id": "CID_029_Athena_Commando_F_Halloween", "name": "Pink Ghoul Trooper"},
    {"id": "CID_030_Athena_Commando_M_Halloween", "name": "Purple Skull Trooper"},
    {"id": "CID_028_Athena_Commando_F", "name": "OG Renegade Raider"},
    {"id": "CID_017_Athena_Commando_M", "name": "OG Aerial Assault"},
]

STYLES = ["raika", "rift", "kayy", "storm", "legacy"]


def main():
    out_dir = Path("img/style_previews")
    out_dir.mkdir(parents=True, exist_ok=True)

    for i, style_name in enumerate(STYLES):
        out_path = out_dir / f"{style_name}.png"

        items = [
            CosmeticItem({
                "id": skin["id"],
                "name": skin["name"],
                "rarity": {"value": "mythic"},
                "type": {"value": "outfit"},
                "series": {},
                "images": {"icon": ""},
            })
            for skin in SKINS
        ]

        style_user = FAKE_USER.copy()
        style_user["style"] = i

        try:
            render_raika_style(
                header="Outfits",
                user_data=style_user,
                arr=items,
                nametosave=str(out_path),
                cache=None,
                theme_key="dark",
            )
            img = Image.open(out_path).convert("RGB")
            img.thumbnail((900, 900), Image.Resampling.LANCZOS)
            img.save(out_path, optimize=True, compress_level=9)
            print(f"✅ {style_name}.png generated (Dark theme)")
        except Exception as e:
            print(f"❌ Error on {style_name}: {e}")


if __name__ == "__main__":
    main()