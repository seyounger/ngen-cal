from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel

from ngen.init_config import format_serializers
from ngen.init_config import serializer_deserializer as serde
from ngen.init_config.units import CommonUnits, Field


class Dhbv2MtsWarmup(BaseModel):
    """``warmup`` block of the δHBV2.0 MTS BMI config.

    Unset keys are left out, so the BMI's defaults apply (``cycle_days: 7``,
    ``daily_mode: periodic``, ``daily_warmup_days: 351``,
    ``hourly_mode: periodic``, ``hourly_warmup_hours: 168``). Only the
    ``periodic`` modes are validated against the original δHBV2.0 MTS model.
    """

    cycle_days: Optional[int] = Field(
        None, ge=1, description="days between daily-to-hourly state handoffs"
    )
    daily_mode: Optional[Literal["periodic", "once", "cold"]] = None
    daily_warmup_days: Optional[int] = Field(
        None, ge=1, description="daily spin-up length; ignored when daily_mode is cold"
    )
    hourly_mode: Optional[Literal["periodic", "cold"]] = None
    hourly_warmup_hours: Optional[int] = Field(
        None,
        ge=24,
        multiple_of=24,
        description="hourly spin-up length; ignored when hourly_mode is cold",
    )


class Dhbv2Mts(serde.YamlSerializerDeserializer):
    """Per-catchment init config for the δHBV2.0 MTS BMI
    (``dhbv2.mts_bmi.MtsDeltaModelBmi``).

    Source: https://github.com/NOAA-OWP/dhbv2 (keys checked against commit
    811769a, 2026-10-05; see that repo's ``docs/3-configurations.md``).

    Field names match the BMI config keys. Fields present in the input
    data are emitted; absent fields are excluded from output. The BMI
    initializes unset static variables to 0.0 and normalizes them
    against training statistics.

    ``pet_method`` and ``latitude``, which upstream's example MTS configs
    carry, are read only by the daily BMI (``dhbv2.bmi.DeltaModelBmi``); the
    MTS BMI always computes Penman-Monteith PET, so they are not modeled here.
    """

    catchment_id: Optional[str] = Field(None, description="catchment id (bookkeeping only)")
    catchment_name: Optional[str] = Field(None, description="catchment name (bookkeeping only)")

    aridity: Optional[float] = Field(None, units=CommonUnits.Dimensionless, description="aridity index")
    # NOTE: the BMI source (mts_bmi.py _static_input_vars) and upstream docs declare
    # meanP and ETPOT_Hargr as `mm d-1`, but the model was trained on annual values based on the
    # normalization statistics (meanP ~1,000,
    # ETPOT_Hargr ~1,000 — plausible as mm/yr, not mm/d).
    # Pass annual values in mm yr-1; do not convert to daily.
    meanP: Optional[float] = Field(None, units="mm/year", description="mean annual precipitation")
    ETPOT_Hargr: Optional[float] = Field(None, units="mm/year", description="Hargreaves PET")
    NDVI: Optional[float] = Field(
        None, units=CommonUnits.Dimensionless, description="normalized difference vegetation index"
    )
    FW: Optional[float] = Field(None, units="mm/day", description="free water")

    meanslope: Optional[float] = Field(None, units="meter/kilometer", description="basin mean slope")
    meanelevation: Optional[float] = Field(None, units=CommonUnits.Meter, description="basin mean elevation")

    meanTa: Optional[float] = Field(None, units="degC", description="mean annual temperature")
    seasonality_P: Optional[float] = Field(
        None, units=CommonUnits.Dimensionless, description="precipitation seasonality"
    )
    seasonality_PET: Optional[float] = Field(
        None, units=CommonUnits.Dimensionless, description="PET seasonality"
    )

    SoilGrids1km_sand: Optional[float] = Field(None, units="percent")
    SoilGrids1km_clay: Optional[float] = Field(None, units="percent")
    SoilGrids1km_silt: Optional[float] = Field(None, units="percent")

    HWSD_clay: Optional[float] = Field(None, units="percent")
    HWSD_gravel: Optional[float] = Field(None, units="percent")
    HWSD_sand: Optional[float] = Field(None, units="percent")
    HWSD_silt: Optional[float] = Field(None, units="percent")

    T_clay: Optional[float] = Field(None, units="percent")
    T_gravel: Optional[float] = Field(None, units="percent")
    T_sand: Optional[float] = Field(None, units="percent")
    T_silt: Optional[float] = Field(None, units="percent")

    glaciers: Optional[float] = Field(None, units="percent", description="glacier fraction")
    permafrost: Optional[float] = Field(
        None, units=CommonUnits.Dimensionless, description="permafrost fraction"
    )
    snow_fraction: Optional[float] = Field(None, units="percent", description="snow fraction")
    snowfall_fraction: Optional[float] = Field(None, units="percent", description="snowfall fraction")

    # NOTE: the BMI declares `m2`, but values are log10(m2) (e.g. -14.05 in upstream's
    # example config), so this is dimensionless to keep pint from converting it as an area.
    permeability: Optional[float] = Field(
        None, units=CommonUnits.Dimensionless, description="bedrock permeability, log10(m2)"
    )
    Porosity: Optional[float] = Field(
        None, units=CommonUnits.Dimensionless, description="active-layer porosity"
    )

    uparea: Optional[float] = Field(None, units="kilometer**2", description="upstream area")
    catchsize: Optional[float] = Field(None, units="kilometer**2", description="catchment area")
    lengthkm: Optional[float] = Field(None, units="kilometer", description="stream network length")

    model_dir: str = "/home/ec2-user/models/dhbv_2_mts"
    dtype: Optional[str] = Field(
        None, description="numpy/torch dtype name; BMI default float64, trained weights use float32"
    )
    time_step_size: Optional[int] = Field(None, units=CommonUnits.Second, description="BMI time step")
    # NOTE: as of 811769a the MTS BMI takes `verbose` only as a constructor argument and
    # does not read it from this file; kept because upstream's configs and docs include it.
    verbose: bool = False
    warmup: Optional[Dhbv2MtsWarmup] = None

    def to_yaml_str(self) -> str:
        return format_serializers.to_yaml_str(self.dict(by_alias=True, exclude_none=True))

    class Config(serde.YamlSerializerDeserializer.Config):
        fields = {
            "aridity": {"description": "aridity index [-]"},
            "meanP": {"description": "mean annual precipitation [mm yr-1]"},
            "ETPOT_Hargr": {"description": "Hargreaves PET [mm yr-1]"},
            "NDVI": {"description": "normalized difference vegetation index [-]"},
            "FW": {"description": "free water [mm d-1]"},
            "meanslope": {"description": "basin mean slope [m km-1]"},
            "meanelevation": {"description": "basin mean elevation [m]"},
            "meanTa": {"description": "mean annual temperature [degC]"},
            "seasonality_P": {"description": "precipitation seasonality [-]"},
            "seasonality_PET": {"description": "PET seasonality [-]"},
            "SoilGrids1km_sand": {"description": "SoilGrids sand composition [percent]"},
            "SoilGrids1km_clay": {"description": "SoilGrids clay composition [percent]"},
            "SoilGrids1km_silt": {"description": "SoilGrids silt composition [percent]"},
            "HWSD_clay": {"description": "HWSD clay composition [percent]"},
            "HWSD_gravel": {"description": "HWSD gravel composition [percent]"},
            "HWSD_sand": {"description": "HWSD sand composition [percent]"},
            "HWSD_silt": {"description": "HWSD silt composition [percent]"},
            "T_clay": {"description": "textured soil clay fraction [percent]"},
            "T_gravel": {"description": "textured soil gravel fraction [percent]"},
            "T_sand": {"description": "textured soil sand fraction [percent]"},
            "T_silt": {"description": "textured soil silt fraction [percent]"},
            "glaciers": {"description": "glacier fraction [percent]"},
            "permafrost": {"description": "permafrost fraction [-]"},
            "snow_fraction": {"description": "snow fraction [percent]"},
            "snowfall_fraction": {"description": "snowfall fraction [percent]"},
            "permeability": {"description": "bedrock permeability [log10(m2)]"},
            "Porosity": {"description": "active-layer porosity [-]"},
            "uparea": {"description": "upstream area [km2]"},
            "catchsize": {"description": "catchment area [km2]"},
            "lengthkm": {"description": "stream network length [km]"},
            "catchment_id": {"description": "catchment id (bookkeeping only)"},
            "catchment_name": {"description": "catchment name (bookkeeping only)"},
            "model_dir": {"description": "path to dhbv2 model weights directory"},
            "dtype": {"description": "BMI array dtype, e.g. float32 (BMI default float64)"},
            "time_step_size": {"description": "BMI time step [s] (BMI default 3600)"},
            "verbose": {"description": "enable verbose logging"},
            "warmup": {"description": "MTS state warmup schedule"},
        }
