#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mapiuvannya oblastej Ukrayiny.
"""

# UID oblastej z API alerts.in.ua (oficijni)
# https://devs.alerts.in.ua

REGIONS = {
    "vinnytska": {
        "uid": 4,
        "name": "Вінницька область",
        "center": "м. Вінниця",
        "center_uid": 36,
        "city_filter": "Вінницький район",
    },
    "volynska": {
        "uid": 8,
        "name": "Волинська область",
        "center": "м. Луцьк",
        "center_uid": 140,
        "city_filter": "Луцький район",
    },
    "dnipropetrovska": {
        "uid": 9,
        "name": "Дніпропетровська область",
        "center": "м. Дніпро",
        "center_uid": 332,
        "city_filter": "м. Дніпро",
    },
    "donetska": {
        "uid": 28,
        "name": "Донецька область",
        "center": "м. Донецьк",
        "center_uid": None,
        "city_filter": None,
    },
    "zhitymirska": {
        "uid": 10,
        "name": "Житомирська область",
        "center": "м. Житомир",
        "center_uid": 59,
        "city_filter": "Житомирський район",
    },
    "zakarpatska": {
        "uid": 11,
        "name": "Закарпатська область",
        "center": "м. Ужгород",
        "center_uid": 200,
        "city_filter": "Ужгородський район",
    },
    "zaporizka": {
        "uid": 12,
        "name": "Запорізька область",
        "center": "м. Запоріжжя",
        "center_uid": 564,
        "city_filter": "м. Запоріжжя",
    },
    "ivano-frankivska": {
        "uid": 13,
        "name": "Івано-Франківська область",
        "center": "м. Івано-Франківськ",
        "center_uid": 113,
        "city_filter": "Івано-Франківський район",
    },
    "kiivska": {
        "uid": 14,
        "name": "Київська область",
        "center": "м. Київ",
        "center_uid": 31,
        "city_filter": "м. Київ",
    },
    "kirovogradska": {
        "uid": 15,
        "name": "Кіровоградська область",
        "center": "м. Кропивницький",
        "center_uid": 81,
        "city_filter": "Кропивницький район",
    },
    "luganska": {
        "uid": 16,
        "name": "Луганська область",
        "center": "м. Луганськ",
        "center_uid": None,
        "city_filter": None,
    },
    "lvivska": {
        "uid": 27,
        "name": "Львівська область",
        "center": "м. Львів",
        "center_uid": 145,
        "city_filter": "Львівський район",
    },
    "mikolaivska": {
        "uid": 17,
        "name": "Миколаївська область",
        "center": "м. Миколаїв",
        "center_uid": 98,
        "city_filter": "Миколаївський район",
    },
    "odeska": {
        "uid": 18,
        "name": "Одеська область",
        "center": "м. Одеса",
        "center_uid": 104,
        "city_filter": "Одеський район",
    },
    "poltavska": {
        "uid": 19,
        "name": "Полтавська область",
        "center": "м. Полтава",
        "center_uid": 109,
        "city_filter": "Полтавський район",
    },
    "rivnenska": {
        "uid": 5,
        "name": "Рівненська область",
        "center": "м. Рівне",
        "center_uid": 112,
        "city_filter": "Рівненський район",
    },
    "sumska": {
        "uid": 20,
        "name": "Сумська область",
        "center": "м. Суми",
        "center_uid": 114,
        "city_filter": "Сумський район",
    },
    "ternopilska": {
        "uid": 21,
        "name": "Тернопільська область",
        "center": "м. Тернопіль",
        "center_uid": 119,
        "city_filter": "Тернопільський район",
    },
    "kharkivska": {
        "uid": 22,
        "name": "Харківська область",
        "center": "м. Харків",
        "center_uid": 1293,
        "city_filter": "м. Харків",
    },
    "khersonska": {
        "uid": 23,
        "name": "Херсонська область",
        "center": "м. Херсон",
        "center_uid": 132,
        "city_filter": "Херсонський район",
    },
    "khmelnytska": {
        "uid": 3,
        "name": "Хмельницька область",
        "center": "м. Хмельницький",
        "center_uid": 134,
        "city_filter": "Хмельницький район",
    },
    "cherska": {
        "uid": 24,
        "name": "Черкаська область",
        "center": "м. Черкаси",
        "center_uid": 152,
        "city_filter": "Черкаський район",
    },
    "chernivecka": {
        "uid": 26,
        "name": "Чернівецька область",
        "center": "м. Чернівці",
        "center_uid": 137,
        "city_filter": "Чернівецький район",
    },
    "chernihivska": {
        "uid": 25,
        "name": "Чернігівська область",
        "center": "м. Чернігів",
        "center_uid": 140,
        "city_filter": "Чернігівський район",
    },
    "kr": {
        "uid": 29,
        "name": "АР Крим",
        "center": "м. Сімферополь",
        "center_uid": None,
        "city_filter": None,
    },
}


def get_region_list():
    """Повертає відсортований список областей для меню."""
    result = []
    for key, info in REGIONS.items():
        result.append({
            "key": key,
            "name": info["name"],
            "center": info["center"],
        })
    result.sort(key=lambda x: x["name"])
    return result


def get_region(key):
    """Повертає інформацію про регіон."""
    return REGIONS.get(key)
