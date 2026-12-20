"""A retrieval experiment on invented technical text. No legal conclusions."""

from ..core import Profile, phrases


PROFILE = Profile("claims/v1", (
    phrases("temperature_sensing", "temperature sensor", "thermal probe",
            "sensor de temperatura", "sonda térmica"),
    phrases("flow_control", "valve", "válvula"),
    phrases("spatial_relation", "upstream of", "downstream of", "aguas arriba de",
            "aguas abajo de"),
    phrases("negation", "no", "not", "without", "sin"),
))
