"""Tests de los partidos que no vienen de la FPV (Mundial de Clubes, amistosos)."""

import json
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from voley import config, manual


def escribir(contenido) -> str:
    tmp = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
    json.dump(contenido, tmp, ensure_ascii=False)
    tmp.close()
    return tmp.name


class TestManual(unittest.TestCase):
    def test_sin_archivo_no_es_error(self):
        matches, warnings = manual.load("/ruta/que/no/existe.json")
        self.assertEqual(matches, [])
        self.assertEqual(warnings, [])

    def test_convierte_una_entrada(self):
        path = escribir([{
            "id": "mundial-2026-01",
            "start": "2026-12-08T18:30",
            "home": "Alianza Lima",
            "away": "Osasco",
            "venue": "São Paulo",
            "competition": "Mundial de Clubes 2026",
        }])
        matches, warnings = manual.load(path)
        Path(path).unlink()

        self.assertEqual(warnings, [])
        self.assertEqual(len(matches), 1)
        match = matches[0]
        self.assertEqual(match.start.hour, 18)
        self.assertEqual(match.start.minute, 30)
        self.assertEqual(match.start.utcoffset().total_seconds(), -5 * 3600)
        self.assertEqual(match.manual_id, "mundial-2026-01")
        self.assertEqual(match.calendar_key, "mundial-2026-01")
        self.assertEqual(match.external_key, "mundial-2026-01")
        self.assertIn("Mundial de Clubes", match.summary)
        self.assertTrue(match.is_home)

    def test_equipo_visitante(self):
        path = escribir([{
            "id": "x", "start": "2026-12-10T11:30",
            "home": "Eczacıbaşı Peron Istanbul", "away": "Alianza Lima",
        }])
        matches, _ = manual.load(path)
        Path(path).unlink()
        self.assertFalse(matches[0].is_home)
        self.assertIn("Alianza Lima", matches[0].summary)

    def test_entrada_incompleta_se_ignora_con_aviso(self):
        path = escribir([
            {"id": "ok", "start": "2026-12-08T18:30", "home": "Alianza Lima", "away": "X"},
            {"start": "2026-12-09T11:30", "home": "Alianza Lima"},   # sin id ni away
        ])
        matches, warnings = manual.load(path)
        Path(path).unlink()
        self.assertEqual(len(matches), 1)
        self.assertEqual(len(warnings), 1)

    def test_fecha_invalida_no_rompe_el_resto(self):
        path = escribir([
            {"id": "malo", "start": "no-es-fecha", "home": "A", "away": "B"},
            {"id": "bueno", "start": "2026-12-08T18:30", "home": "A", "away": "B"},
        ])
        matches, warnings = manual.load(path)
        Path(path).unlink()
        self.assertEqual(len(matches), 1)
        self.assertEqual(len(warnings), 1)

    def test_archivo_json_roto_avisa_claro(self):
        tmp = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
        tmp.write("{ esto no es json ")
        tmp.close()
        with self.assertRaises(manual.ManualError):
            manual.load(tmp.name)
        Path(tmp.name).unlink()

    def test_debe_ser_una_lista(self):
        path = escribir({"id": "uno"})
        with self.assertRaises(manual.ManualError):
            manual.load(path)
        Path(path).unlink()


class TestArchivoReal(unittest.TestCase):
    """El archivo que viaja en el repo debe ser válido."""

    def test_el_del_repositorio_carga(self):
        matches, warnings = manual.load()
        if not Path(config.MANUAL_FILE).exists():
            self.skipTest("no hay archivo de partidos manuales en este checkout")
        self.assertEqual(warnings, [], f"avisos inesperados: {warnings}")
        self.assertGreater(len(matches), 0)
        for match in matches:
            self.assertNotEqual(match.calendar_key, "")
            self.assertTrue(match.competition)


if __name__ == "__main__":
    unittest.main()
