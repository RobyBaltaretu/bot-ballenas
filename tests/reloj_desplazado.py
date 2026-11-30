"""P10-T05: ejecuta la batería con el reloj desplazado N días (time.time, datetime.now/utcnow y date.today a la vez).
Uso: .venv\Scripts\python tests\reloj_desplazado.py 365      (o -400, 1500...). Si una prueba falla aquí y no con el
reloj real, depende del día en que se ejecuta. No es una prueba (no empieza por test_): se lanza a mano."""
import sys
import time
if __name__ == "__main__":
    import datetime as _dt
    _real = time.time
    DESFASE = float(sys.argv[1]) * 86400
    time.time = lambda: _real() + DESFASE

    class DT(_dt.datetime):
        @classmethod
        def now(cls, tz=None):
            return _dt.datetime.fromtimestamp(time.time(), tz)

        @classmethod
        def utcnow(cls):
            return _dt.datetime.utcfromtimestamp(time.time())

    class D(_dt.date):
        @classmethod
        def today(cls):
            return _dt.date.fromtimestamp(time.time())
    _dt.datetime, _dt.date = DT, D
    import unittest
    unittest.main(module=None, argv=["x", "discover", "-s", "tests", "-t", "."], exit=False)
