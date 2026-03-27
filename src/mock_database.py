"""Static city knowledge used by the forecasting tools."""

CITY_PROFILES = {
    "Chicago": {
        "baseline_rides": 285000,
        "weather_zone": "midwest",
        "event_density": "high",
        "peak_hours": ["7am", "8am", "5pm", "6pm", "10pm", "11pm"],
    },
    "New York": {
        "baseline_rides": 520000,
        "weather_zone": "northeast",
        "event_density": "very_high",
        "peak_hours": ["7am", "8am", "9am", "5pm", "6pm", "7pm", "11pm", "12am"],
    },
    "Los Angeles": {
        "baseline_rides": 195000,
        "weather_zone": "socal",
        "event_density": "high",
        "peak_hours": ["7am", "8am", "5pm", "6pm", "7pm", "9pm", "10pm"],
    },
    "Dallas": {
        "baseline_rides": 98000,
        "weather_zone": "south",
        "event_density": "medium",
        "peak_hours": ["7am", "8am", "5pm", "6pm", "10pm"],
    },
    "Miami": {
        "baseline_rides": 115000,
        "weather_zone": "tropical",
        "event_density": "high",
        "peak_hours": ["8am", "9am", "6pm", "7pm", "10pm", "11pm", "12am"],
    },
}

WEATHER_ZONES = {
    "midwest": {
        "spring": {"temp_range": (45, 68), "conditions": ["cloudy", "rainy", "partly_cloudy", "sunny"], "precip_range": (20, 60)},
        "summer": {"temp_range": (72, 95), "conditions": ["sunny", "humid", "thunderstorms", "partly_cloudy"], "precip_range": (10, 50)},
        "fall": {"temp_range": (38, 62), "conditions": ["cloudy", "windy", "rainy", "partly_cloudy"], "precip_range": (25, 55)},
        "winter": {"temp_range": (10, 35), "conditions": ["snowing", "freezing_rain", "cloudy", "clear_cold"], "precip_range": (30, 70)},
    },
    "northeast": {
        "spring": {"temp_range": (42, 65), "conditions": ["rainy", "partly_cloudy", "sunny", "foggy"], "precip_range": (25, 55)},
        "summer": {"temp_range": (75, 92), "conditions": ["sunny", "humid", "thunderstorms", "hazy"], "precip_range": (15, 45)},
        "fall": {"temp_range": (40, 60), "conditions": ["cloudy", "windy", "crisp", "rainy"], "precip_range": (20, 50)},
        "winter": {"temp_range": (18, 38), "conditions": ["snowing", "sleet", "cloudy", "clear_cold"], "precip_range": (35, 75)},
    },
    "socal": {
        "spring": {"temp_range": (58, 78), "conditions": ["sunny", "partly_cloudy", "marine_layer", "clear"], "precip_range": (5, 20)},
        "summer": {"temp_range": (68, 95), "conditions": ["sunny", "hot", "dry", "clear"], "precip_range": (0, 10)},
        "fall": {"temp_range": (60, 82), "conditions": ["sunny", "santa_ana_winds", "dry", "partly_cloudy"], "precip_range": (5, 15)},
        "winter": {"temp_range": (48, 68), "conditions": ["rainy", "partly_cloudy", "sunny", "cool"], "precip_range": (20, 50)},
    },
    "south": {
        "spring": {"temp_range": (62, 85), "conditions": ["sunny", "humid", "thunderstorms", "partly_cloudy"], "precip_range": (20, 50)},
        "summer": {"temp_range": (82, 105), "conditions": ["hot", "very_humid", "thunderstorms", "sunny"], "precip_range": (15, 45)},
        "fall": {"temp_range": (55, 78), "conditions": ["sunny", "mild", "partly_cloudy", "breezy"], "precip_range": (10, 35)},
        "winter": {"temp_range": (35, 60), "conditions": ["cool", "sunny", "cloudy", "occasional_frost"], "precip_range": (15, 40)},
    },
    "tropical": {
        "spring": {"temp_range": (72, 88), "conditions": ["sunny", "humid", "brief_showers", "partly_cloudy"], "precip_range": (25, 55)},
        "summer": {"temp_range": (78, 93), "conditions": ["hot_humid", "thunderstorms", "tropical_rain", "sunny"], "precip_range": (40, 75)},
        "fall": {"temp_range": (75, 88), "conditions": ["humid", "tropical_storms", "partly_cloudy", "sunny"], "precip_range": (35, 65)},
        "winter": {"temp_range": (60, 78), "conditions": ["sunny", "mild", "breezy", "clear"], "precip_range": (10, 30)},
    },
}

EVENT_TEMPLATES = {
    "very_high": [
        {"name": "Broadway Show Marathon", "type": "entertainment", "attendance": 15000},
        {"name": "NBA Game", "type": "sports", "attendance": 19500},
        {"name": "Tech Conference", "type": "business", "attendance": 8000},
        {"name": "Food Festival", "type": "cultural", "attendance": 25000},
        {"name": "Concert at MSG", "type": "entertainment", "attendance": 20000},
        {"name": "Marathon", "type": "sports", "attendance": 50000},
    ],
    "high": [
        {"name": "NFL Game", "type": "sports", "attendance": 62000},
        {"name": "Music Festival", "type": "entertainment", "attendance": 30000},
        {"name": "Art Exhibition Opening", "type": "cultural", "attendance": 5000},
        {"name": "Comedy Show", "type": "entertainment", "attendance": 3000},
        {"name": "Farmers Market", "type": "cultural", "attendance": 8000},
    ],
    "medium": [
        {"name": "College Football Game", "type": "sports", "attendance": 45000},
        {"name": "State Fair", "type": "cultural", "attendance": 20000},
        {"name": "Business Expo", "type": "business", "attendance": 6000},
        {"name": "Local Concert", "type": "entertainment", "attendance": 5000},
    ],
}
