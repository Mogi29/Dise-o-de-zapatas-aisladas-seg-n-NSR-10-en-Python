"""Potencial de licuación con el SPT (Youd et al., 2001; NSR-10 H.7.4 y H.10.2.2.2)."""

from .spt import (ResultadoLicuacion, correccion_finos, crr_75, csr, evaluar_licuacion, factor_k_sigma,
                  factor_magnitud, factor_rd)

__all__ = ["ResultadoLicuacion", "correccion_finos", "crr_75", "csr", "evaluar_licuacion", "factor_k_sigma",
           "factor_magnitud", "factor_rd"]
