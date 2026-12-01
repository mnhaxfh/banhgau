"""
examples_data.py
----------------
Kho câu ví dụ đã biên soạn cho bài điền từ trong ngữ cảnh.
"""

from typing import Dict

EXAMPLES: Dict[str, Dict[str, str]] = {
    "adolescence": {
        "sentence": "Adolescence is the time between childhood and adulthood.",
        "cloze": "______ is the time between childhood and adulthood.",
    },
    "abandon": {
        "sentence": "The company decided to abandon the failing project.",
        "cloze": "The company decided to ______ the failing project.",
    },
    "accurate": {
        "sentence": "The weather forecast was surprisingly accurate this morning.",
        "cloze": "The weather forecast was surprisingly ______ this morning.",
    },
    "brilliant": {
        "sentence": "She had a brilliant idea that solved the complex problem.",
        "cloze": "She had a ______ idea that solved the complex problem.",
    },
    "challenge": {
        "sentence": "Learning a new language every day is an exciting challenge.",
        "cloze": "Learning a new language every day is an exciting ______.",
    },
    "determine": {
        "sentence": "Careful research helps determine the best course of action.",
        "cloze": "Careful research helps ______ the best course of action.",
    },
    "efficient": {
        "sentence": "The new system provides an efficient way to manage time.",
        "cloze": "The new system provides an ______ way to manage time.",
    },
    "fascinate": {
        "sentence": "The mystery of outer space continues to fascinate scientists.",
        "cloze": "The mystery of outer space continues to ______ scientists.",
    },
    "genuine": {
        "sentence": "Her genuine smile made everyone feel welcome and comfortable.",
        "cloze": "Her ______ smile made everyone feel welcome and comfortable.",
    },
    "harmony": {
        "sentence": "All members of the community lived together in peace and harmony.",
        "cloze": "All members of the community lived together in peace and ______.",
    },
    "immobilise": {
        "sentence": "The doctor had to immobilise the patient's injured arm with a cast.",
        "cloze": "The doctor had to ______ the patient's injured arm with a cast.",
    },
    "innovative": {
        "sentence": "The team introduced an innovative design for the new product.",
        "cloze": "The team introduced an ______ design for the new product.",
    },
    "prospect": {
        "sentence": "The new job offers excellent prospects for career growth.",
        "cloze": "The new job offers excellent ______ for career growth.",
        "answer": "prospects",
    },
    "apple": {
        "sentence": "An apple a day keeps the doctor away.",
        "cloze": "An ______ a day keeps the doctor away.",
    },
}
