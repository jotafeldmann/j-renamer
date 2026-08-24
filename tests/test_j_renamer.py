\
"""Unit tests for j-renamer.py."""

from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = PROJECT_ROOT / "j-renamer.py"

SPEC = importlib.util.spec_from_file_location("j_renamer", SCRIPT_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Could not load {SCRIPT_PATH}")

j_renamer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(j_renamer)


class ProposeNameTests(unittest.TestCase):
    """Regression tests based on real filenames."""

    def test_real_world_examples(self):
        cases = {
            "Tokugawa Sex Ban.1972.576p.BDRip-AVC.ZONE.mkv":
                "Tokugawa Sex Ban (1972).mkv",
            r"How\.To.Divorce.During.The.War.2026.1080p.WEB.DL.AAC.2.0.H.264.SamFisher.mkv":
                "How To Divorce During The War (2026).mkv",
            "The.Soundman.2025.1080p.HMAX.WEB-DL.DDP5.1.x264-MAX.mkv":
                "The Soundman (2025).mkv",
            "The.Songbirds.Secret.2025.1080p.WEB.DL.DDP.5.1.H.264.NGP.mkv":
                "The Songbirds Secret (2025).mkv",
            "Zatoichi.Darkness.Is.His.Ally.1989.1080p.MUBI.WEB.DL.AAC2.0.HFR.H.264.SiGLA.mkv":
                "Zatoichi Darkness Is His Ally (1989).mkv",
            "Porcelain.2024.1080p.WEB-DL.AAC2.0.x264-ZTR.mkv":
                "Porcelain (2024).mkv",
            "Tik.Tak.2015.1080p.MUBI.WEB-DL.AAC2.0.x264-KUCHU.mkv":
                "Tik Tak (2015).mkv",
            "Metello.1970.1080p.BluRay.FLAC.x264-HANDJOB.mkv":
                "Metello (1970).mkv",
            "Honogurai.mizu.no.soko.kara.2002.REPACK.1080p.BluRay.DD+5.1.x264-POH.mkv":
                "Honogurai mizu no soko kara (2002).mkv",
            "Spring.23.2024.1080p.WEB.DL.AAC2.0.x264.ZTR.mkv":
                "Spring 23 (2024).mkv",
            "After.the.Cat.2024.1080p.WEB-DL.AAC.2.0.H264-SUDE.mkv":
                "After the Cat (2024).mkv",
            "Manhunt.1976.576p.BluRay.x264-PTP.mkv":
                "Manhunt (1976).mkv",
            "Yakuza.tosei.no.sutekina.menmen.1988.1080p.AMZN.WEB-DL.DDP2.0.H.264-GMRRH.mkv":
                "Yakuza tosei no sutekina menmen (1988).mkv",
            "I.Do.Not.Care.If.We.Go.Down.in.History.as.Barbarians.2018.1080p.AMZN.WEB-DL.DDP2.0.H.264.mkv":
                "I Do Not Care If We Go Down in History as Barbarians (2018).mkv",
            "The.Spy.Who.Came.in.from.the.Cold.1965.1080p.BluRay.X264-AMIABLE.mkv":
                "The Spy Who Came in from the Cold (1965).mkv",
            "God.Is.Shy.2025.1080p.MUBI.WEB.DL.AAC2.0.x264.KUCHU.mkv":
                "God Is Shy (2025).mkv",
            "Mister Lonely 2007 1080p BluRay x264-OFT.mkv":
                "Mister Lonely (2007).mkv",
            "Ayudame.a.pasar.la.noche.2017.1080p.AMZN.WEB-DL.DDP5.1.H.264-TEPES.mkv":
                "Ayudame a pasar la noche (2017).mkv",
            "Turtles.Swim.Faster.Than.Expected.2005.1080p.WEBRip.x264.AAC-[YTS.MX].mp4":
                "Turtles Swim Faster Than Expected (2005).mp4",
            "Turtles.Swim.Faster.Than.Expected.2005.1080p.WEBRip.x264.AAC-[YTS.MX].srt":
                "Turtles Swim Faster Than Expected (2005).srt",
            "Cephalopod.2010.1080p.MUBI.WEB-DL.AAC.2.0.H.264-KUCHU.mkv":
                "Cephalopod (2010).mkv",
            "Smooth.Talk.1985.1080p.BluRay.x264-[YTS.AG].mp4":
                "Smooth Talk (1985).mp4",
            "La.danse.des.renards.2026.FRENCH.1080p.WEB.H264-PiCKLES.mkv":
                "La danse des renards (2026).mkv",
            "La.danse.des.renards.2026.FRENCH.1080p.WEB.H264-PiCKLES.srt":
                "La danse des renards (2026).srt",
            "Everything,.Everything.2017.1080p.BluRay.x264-[YTS.AM].mp4":
                "Everything, Everything (2017).mp4",
            "Viento.Aparte.2014.1080p.AMZN.WEB-DL.DDP2.0.H.264-HomeWood.mkv":
                "Viento Aparte (2014).mkv",
        }

        for original_name, expected_name in cases.items():
            with self.subTest(original_name=original_name):
                proposed_name, status, _reason = j_renamer.propose_name(original_name)
                self.assertEqual(expected_name, proposed_name)
                self.assertEqual("pending", status)

    def test_filename_without_year_requires_review(self):
        original_name = (
            "[North Korean cartoon] Greedy Hog - Mr Esperato "
            "(480p, h264, youtube).mp4"
        )

        proposed_name, status, reason = j_renamer.propose_name(original_name)

        self.assertEqual("", proposed_name)
        self.assertEqual("review", status)
        self.assertIn("1896", reason)

    def test_multiple_possible_years_require_review(self):
        original_name = "2001.A.Space.Odyssey.1968.1080p.BluRay.mkv"

        proposed_name, status, _reason = j_renamer.propose_name(original_name)

        self.assertEqual("", proposed_name)
        self.assertEqual("review", status)

    def test_already_normalized_filename_is_skipped(self):
        original_name = "Metello (1970).mkv"

        proposed_name, status, _reason = j_renamer.propose_name(original_name)

        self.assertEqual("Metello (1970).mkv", proposed_name)
        self.assertEqual("skipped", status)


if __name__ == "__main__":
    unittest.main()
