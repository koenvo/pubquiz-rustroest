"""Knipt de pubquiz-fragmenten "Is het een goal of een blok?".

Gebruik:  uv run python knip.py            (alle fragmenten)
          uv run python knip.py 41 18      (alleen bronvideo 41 en 18)

Zolang VOLGORDE leeg is komen de clips in voorbeeld/ met het bronnummer als naam.
Met een ingevulde VOLGORDE komen ze in clips/ als 01..10 in quizvolgorde.

Per fragment:
  NN_vraag.mp4     tot net voor de afloop, eindigt met een bevroren beeld
  NN_antwoord.mp4  het fragment inclusief afloop en herhaling, zelfde uitsnede

Pas `knip` aan om het stopmoment te verschuiven (seconden in de bronvideo).
"""

import subprocess
import sys
from pathlib import Path

HIER = Path(__file__).parent
BRON = HIER / "bron"
BEVRIES = 2.0  # seconden stilstaand beeld aan het eind van de vraagclip

# bronnummer: (start, knip, (boven, onder) als fractie van de beeldhoogte, antwoord)
FRAGMENTEN = {
    41: (0.00, 3.84, (0.08, 0.65), "blok"),
    35: (0.00, 1.61, (0.25, 1.00), "blok"),
    43: (0.00, 1.98, (0.25, 0.82), "blok"),
    18: (0.00, 4.82, (0.30, 0.95), "blok"),
    26: (0.00, 2.17, (0.15, 0.70), "blok"),
    28: (5.05, 7.05, (0.10, 0.70), "blok"),
    14: (0.00, 3.03, (0.28, 0.75), "blok"),
    45: (0.00, 1.67, (0.00, 0.75), "goal"),
    27: (0.00, 1.97, (0.00, 0.85), "goal"),
    32: (0.00, 2.01, (0.00, 1.00), "goal"),
    42: (0.00, 3.97, (0.35, 0.90), "goal"),
    23: (0.00, 1.58, (0.25, 0.89), "goal"),
    9: (0.00, 3.45, (0.22, 0.72), "goal"),
    25: (0.00, 5.68, (0.12, 0.58), "goal"),
    51: (26.00, 30.12, (0.00, 1.00), "goal"),  # eigen opname, liggend beeld
    40: (0.00, 2.75, (0.08, 0.62), "goal"),  # lijkt een blok van nr 23
    52: (4.50, 8.46, (0.18, 0.68), "blok"),  # Heer 19, liggend beeld, zie ZIJKANT
    53: (16.50, 19.92, (0.14, 0.70), "blok"),  # Blok Erik Luyk, liggend beeld, zie ZIJKANT
    54: (0.00, 5.18, (0.00, 0.62), "goal"),  # WhatsApp-video, trainer staat achter het meisje
}

# Afwijkende uitsnede voor de antwoordclip, waar de herhaling anders in beeld staat
# (korf of bal valt anders buiten de band van de vraagclip).
ANTWOORD_BAND = {
    42: (0.15, 0.90),
    23: (0.12, 0.89),
    9: (0.12, 0.72),
    14: (0.18, 0.75),
    40: (0.00, 0.62),
}

# Uitsnede links/rechts als fractie van de beeldbreedte (voor liggende overzichtsbeelden).
ZIJKANT = {
    52: (0.10, 0.64),
    53: (0.00, 0.80),
}

# Quizvolgorde als lijst bronnummers; leeg = voorbeeldmodus.
VOLGORDE: list[int] = [45, 41, 27, 35, 43, 32, 18, 42, 23, 26, 9, 28, 14, 25, 51, 40, 52, 53, 54]

CODEC = ["-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
         "-r", "30", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart"]


def ffmpeg(*args: str) -> None:
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *args], check=True, timeout=120)


def uitsnede(boven: float, onder: float, links: float = 0.0, rechts: float = 1.0) -> str:
    return (f"crop=floor(iw*{rechts - links}/2)*2:floor(ih*{onder - boven}/2)*2:"
            f"floor(iw*{links}/2)*2:floor(ih*{boven}/2)*2,"
            "scale=-2:1080:flags=lanczos")


def maak(naam: str, uit: Path, index: int) -> None:
    start, knip, (boven, onder), _ = FRAGMENTEN[index]
    bron = next(BRON.glob(f"{index:02d}_*.mp4"))
    zij = ZIJKANT.get(index, (0.0, 1.0))
    crop = uitsnede(boven, onder, *zij)

    # Beeld en geluid apart en daarna samenvoegen: tpad en apad in een enkele
    # ffmpeg-aanroep blijft bij sommige bronnen hangen.
    duur, totaal = f"{knip - start:.3f}", f"{knip - start + BEVRIES:.3f}"
    beeld, geluid = uit / f".{naam}_beeld.mp4", uit / f".{naam}_geluid.m4a"
    ffmpeg("-ss", f"{start}", "-t", duur, "-i", str(bron), "-an",
           "-vf", f"{crop},tpad=stop_mode=clone:stop_duration={BEVRIES}", "-t", totaal,
           "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
           "-r", "30", str(beeld))
    ffmpeg("-ss", f"{start}", "-t", duur, "-i", str(bron), "-vn",
           "-af", f"apad=pad_dur={BEVRIES}", "-t", totaal,
           "-c:a", "aac", "-b:a", "160k", str(geluid))
    ffmpeg("-i", str(beeld), "-i", str(geluid), "-c", "copy", "-movflags", "+faststart",
           str(uit / f"{naam}_vraag.mp4"))
    beeld.unlink()
    geluid.unlink()

    ffmpeg("-ss", f"{start}", "-i", str(bron),
           "-vf", uitsnede(*ANTWOORD_BAND.get(index, (boven, onder)), *zij),
           *CODEC, str(uit / f"{naam}_antwoord.mp4"))


def main() -> None:
    kies = {int(a) for a in sys.argv[1:]}
    if VOLGORDE:
        uit, taken = HIER / "clips", [(f"{n:02d}", i) for n, i in enumerate(VOLGORDE, 1)]
    else:
        uit, taken = HIER / "voorbeeld", [(f"{i:02d}", i) for i in FRAGMENTEN]
    uit.mkdir(exist_ok=True)
    for naam, index in taken:
        if kies and index not in kies:
            continue
        maak(naam, uit, index)
        start, knip, _, antwoord = FRAGMENTEN[index]
        print(f"{uit.name}/{naam}  bron {index:02d}  {start:.2f}-{knip:.2f}s  {antwoord}")


if __name__ == "__main__":
    main()
