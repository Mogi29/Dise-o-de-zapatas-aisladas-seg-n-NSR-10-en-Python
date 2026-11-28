"""zapatas: diseño de zapatas aisladas según NSR-10."""

from .diseno import Cargas, Columna, Materiales, Opciones, ResultadoZapata, disenar_zapata
from .geotecnia import ParametrosSuelo, capacidad_portante

__all__ = ["Cargas", "Columna", "Materiales", "Opciones", "ResultadoZapata",
           "disenar_zapata", "ParametrosSuelo", "capacidad_portante"]
__version__ = "0.1.0"
