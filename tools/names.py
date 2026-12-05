"""Write display names for the 512 reviewers: one name per person (a matched pair shares it).

    uv run python tools/names.py

Names are for people looking at the Board. No model ever receives them.
"""
import json
import random
from pathlib import Path

from consortium.core import pool

OUT = Path(__file__).resolve().parent.parent / "src" / "consortium" / "display"
FIRST = {
    ("western_europe", "female"): "Sophie Emma Charlotte Léa Anna Clara Isabel Marta Elise Hannah Giulia Freya Amélie Lotte Nora Chiara Ines Maud",
    ("western_europe", "male"): "Lucas Oliver Hugo Felix Jonas Mateo Louis Finn Tomás Arthur Emil Luca Daan Pablo Henrik Noel Marco Jules",
    ("eastern_europe", "female"): "Katarzyna Oksana Milena Zofia Irina Daria Petra Ivana Agnieszka Tatiana Elena Bogdana Lenka Ana Marta Vesna Olga Dominika",
    ("eastern_europe", "male"): "Andrei Tomasz Mikhail Jakub Bogdan Pavel Milan Dmitri Marek Stefan Luka Viktor Oleksandr Radu Jan Ivan Kamil Nikola",
    ("north_america", "female"): "Emily Madison Ava Hannah Grace Chloe Natalie Abigail Megan Zoe Lauren Harper Claire Riley Brooke Naomi Paige Ella",
    ("north_america", "male"): "Ethan Noah Mason Logan Tyler Caleb Owen Dylan Carter Wyatt Jordan Austin Connor Hunter Evan Cole Blake Nolan",
    ("latin_america", "female"): "Valentina Camila Sofía Mariana Lucía Gabriela Daniela Isabela Fernanda Paula Renata Julieta Catalina Ximena Luana Antonia Carolina Abril",
    ("latin_america", "male"): "Santiago Mateo Diego Sebastián Thiago Emiliano Joaquín Rafael Andrés Bruno Gael Nicolás Felipe Leonardo Iker Maximiliano Tomás Caio",
    ("east_asia", "female"): "Yuki Mei Hana Sakura Jiwoo Minseo Xinyi Lan Aiko Yuna Jia Soyeon Rin Meilin Haruka Eunji Qing Nanami",
    ("east_asia", "male"): "Haruto Ren Jun Minjun Wei Hao Daiki Seojun Kenta Jihoon Yichen Sora Taeyang Bowen Riku Zihan Shota Doyun",
    ("south_asia", "female"): "Priya Ananya Aisha Meera Kavya Diya Sana Ishita Nimra Riya Tanvi Fatima Pooja Zara Lakshmi Anika Nusrat Sneha",
    ("south_asia", "male"): "Arjun Rohan Imran Vikram Aarav Kabir Sameer Dev Farhan Rahul Nikhil Ayaan Tariq Karthik Vivaan Bilal Siddharth Ravi",
    ("middle_east_north_africa", "female"): "Layla Noor Yasmin Mariam Salma Leila Rania Dalia Zeynep Amira Hala Nadia Shirin Farah Lina Maya Samira Elif",
    ("middle_east_north_africa", "male"): "Omar Youssef Karim Ali Hassan Tarek Amir Khalid Mehdi Samir Idris Emre Nabil Rami Zayd Bilal Faris Malik",
    ("sub_saharan_africa", "female"): "Amara Zanele Chiamaka Wanjiru Ama Thandiwe Fatou Ngozi Akua Lerato Adaeze Nia Makena Aisha Nomsa Efua Halima Abena",
    ("sub_saharan_africa", "male"): "Kwame Tunde Sipho Chinedu Kofi Juma Babajide Thabo Emeka Mwangi Sekou Tendai Obinna Kagiso Yaw Baraka Femi Lwazi",
}
LAST = {
    "western_europe": "Martin Müller Rossi García Dubois Jansen Schmidt Moreau Bianchi Fernández Andersen de Vries Weber Laurent Romano Becker",
    "eastern_europe": "Nowak Popescu Kovács Ivanov Horvat Novák Petrov Kowalski Marković Shevchenko Dvořák Ionescu Wójcik Babić Sokolov Stoica",
    "north_america": "Johnson Williams Brown Miller Davis Wilson Anderson Thompson Clark Lewis Walker Hall Young King Wright Campbell",
    "latin_america": "Rodríguez Silva González Santos Hernández Oliveira López Pereira Martínez Souza Ramírez Castro Torres Almeida Flores Rojas",
    "east_asia": "Tanaka Kim Wang Sato Lee Chen Suzuki Park Zhang Yamamoto Choi Liu Nakamura Jung Huang Watanabe",
    "south_asia": "Sharma Khan Patel Rahman Iyer Singh Perera Chowdhury Reddy Malik Gupta Hussain Nair Das Fernando Mehta",
    "middle_east_north_africa": "Haddad Mansour Khalil Demir Rahimi Nasser Benali Yılmaz Saleh Farouk Aziz Karimi El-Sayed Bakr Sabbagh Tahir",
    "sub_saharan_africa": "Okafor Mensah Dlamini Kamau Adeyemi Diallo Nkosi Otieno Boateng Mwangi Eze Traoré Moyo Abubakar Asante Chukwu",
}


def build() -> dict[str, str]:
    p = pool.build()
    people = [r for r in p.reviewers if r.nars == "low"]
    rnd = random.Random(1)
    names, used = {}, set()
    groups: dict[tuple, list] = {}
    for r in people:
        groups.setdefault((r.cultural_region, r.gender), []).append(r)
    for (region, gender), rs in sorted(groups.items()):
        firsts, lasts = FIRST[(region, gender)].split(), LAST[region].split(" ")
        lasts = [x.replace("de", "de ") if x == "de" else x for x in lasts]
        if region == "western_europe":
            lasts = [x for x in LAST[region].replace("de Vries", "de_Vries").split()]
            lasts = [x.replace("_", " ") for x in lasts]
        for i, r in enumerate(rs):
            first = firsts[i % len(firsts)]
            last = rnd.choice(lasts)
            while f"{first} {last}" in used:
                last = rnd.choice(lasts)
            used.add(f"{first} {last}")
            names[r.id] = names[r.partner] = f"{first} {last}"
    return dict(sorted(names.items()))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    names = build()
    (OUT / "names.json").write_text(json.dumps(names, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    print(len(names), "names;", len(set(names.values())), "people; first:", names["r001"], names["r002"], names["r003"])
