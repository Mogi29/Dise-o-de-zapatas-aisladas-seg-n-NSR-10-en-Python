"""Potencial de licuación con el SPT y con el CPT (Youd et al., 2001; NSR-10 H.7.4 y H.10.2.2.2)."""

from .cpt import ResultadoLicuacionCPT, crr_75_cpt, evaluar_licuacion_cpt, factor_kc
from .spt import (ResultadoLicuacion, correccion_finos, crr_75, csr, evaluar_licuacion, factor_k_sigma,
                  factor_magnitud, factor_rd)

__all__ = ["ResultadoLicuacion", "ResultadoLicuacionCPT", "correccion_finos", "crr_75", "crr_75_cpt", "csr",
           "evaluar_licuacion", "evaluar_licuacion_cpt", "factor_k_sigma", "factor_kc", "factor_magnitud",
           "factor_rd"]
