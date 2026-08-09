import sys
import os
import glob
import re
import json
import subprocess

# Standard Bible book abbreviations for mapping
BOOK_MAP = {
    '01-Genesis': 'Gen',
    '02-Exodus': 'Exod',
    '03-Leviticus': 'Lev',
    '04-Numbers': 'Num',
    '05-Deuteronomy': 'Deut',
    '06-Joshua': 'Josh',
    '07-Judges': 'Judg',
    '08-Ruth': 'Ruth',
    '09-1-Samuel': '1Sam',
    '10-2-Samuel': '2Sam',
    '11-1-Kings': '1Kgs',
    '12-2-Kings': '2Kgs',
    '13-1-Chronicles': '1Chr',
    '14-2-Chronicles': '2Chr',
    '15-Ezra': 'Ezra',
    '16-Nehmiah': 'Neh',
    '17-Tobit__Deu': 'Tob',
    '18-Judith__Deu': 'Jdt',
    '19-1-Esther': 'Esth',
    '19-2-Esther-the-rest__Deu': 'AddEsth',
    '20-Job': 'Job',
    '21-1-Psalms': 'Ps',
    '21-2-Psalm-151__Deu': 'Ps151',
    '22-Proverbs': 'Prov',
    '23-Ecclesiastes': 'Eccl',
    '24-Song-of-Songs': 'Song',
    '25-Wisdom__Deu': 'Wis',
    '26-Sirach__Deu': 'Sir',
    '27-Isiah': 'Isa',
    '28-Jeremiah': 'Jer',
    '29-Lamentations': 'Lam',
    '30-Baruch__Deu': 'Bar',
    '31-Ezekiel': 'Ezek',
    '32-1-Daniel': 'Dan',
    '32-2-Daniel-the-rest__Deu': 'AddDan',
    '33-Hosea': 'Hos',
    '34-Joel': 'Joel',
    '35-Amos': 'Amos',
    '36-Obadiah': 'Obad',
    '37-Jonah': 'Jonah',
    '38-Micah': 'Mic',
    '39-Nahum': 'Nah',
    '40-Habakuk': 'Hab',
    '41-Zephaniah': 'Zeph',
    '42-Haggai': 'Hag',
    '43-Zechariah': 'Zech',
    '44-Malachi': 'Mal',
    '45-First-Maccabees__Deu': '1Macc',
    '46-Second-Maccabees__Deu': '2Macc'
}

def clean_text(text):
    return text.strip()

def process_file(filepath):
    filename = os.path.basename(filepath)
    name_without_ext = os.path.splitext(filename)[0]
    book_code = BOOK_MAP.get(name_without_ext, name_without_ext)

    result = subprocess.run(['antiword', '-w', '0', '-m', 'UTF-8.txt', filepath], stdout=subprocess.PIPE, text=True)
    text = result.stdout

    chapters_data = []

    # Some books like Obadiah, Psalm 151 have no chapter heading (or they are just one chapter).
    # Some have headings like "الأصحاح", "الإصحاح", "اَلْمَزْمُورُ", "الاصحاح"
    # Also "سفر" can be used to distinguish the very beginning.

    # We can split by chapter headings.
    # Note that the first element before the first split match will be the book title/intro.
    chapter_splits = re.split(r'(الأصحَاحُ|الإصحاح|اَلْمَزْمُورُ|المزمور|الأصحاح|الاصحاح)\s+([^\n]+)', text)

    # If no splits occurred, the whole book might just be a single chapter.
    if len(chapter_splits) == 1:
        chapter_content = chapter_splits[0]
        verses = extract_verses(chapter_content)
        if verses:
            chapters_data.append({
                "book": f"{book_code}-1",
                "verses": verses
            })
    else:
        # chapter_splits[0] is pre-first-chapter text
        # chapter_splits[1] is the heading type (e.g. "الأصحَاحُ")
        # chapter_splits[2] is the heading title (e.g. "الأَوَّلُ")
        # chapter_splits[3] is the content until the next chapter...
        # So we iterate by 3
        chapter_num = 1
        for i in range(1, len(chapter_splits), 3):
            if i + 2 < len(chapter_splits):
                # heading_type = chapter_splits[i]
                # heading_title = chapter_splits[i+1]
                chapter_content = chapter_splits[i+2]

                verses = extract_verses(chapter_content)
                if verses:
                    chapters_data.append({
                        "book": f"{book_code}-{chapter_num}",
                        "verses": verses
                    })
                chapter_num += 1

    return chapters_data

def extract_verses(chapter_text):
    verses = []
    # Find numbers followed by text.
    # The numbers could be in the form "1", " 1", " 1.", " 1-", etc.
    # We will match: (start of line or space) number (optional . or -) (text until next number)
    matches = re.finditer(r'(?:^|\s)(\d+)[\.\-]?\s*(.*?)(?=(?:^|\s)\d+[\.\-]?\s*|$)', chapter_text.strip(), re.DOTALL)
    for m in matches:
        verse_num = int(m.group(1))
        verse_text = m.group(2).strip()
        # replace newlines in verse text with space
        verse_text = re.sub(r'\s+', ' ', verse_text)
        if verse_text:
            verses.append({
                "v": verse_num,
                "t": verse_text
            })
    return verses

def main():
    all_data = []
    files = sorted(glob.glob('/tmp/file_attachments/www.St-Takla.org___Arabic-Bible-with-Diacritics/*.doc'))
    for filepath in files:
        data = process_file(filepath)
        all_data.extend(data)

    with open('/app/bible.json', 'w', encoding='utf-8') as f:
        json.dump(all_data, f, ensure_ascii=False, indent=4)

if __name__ == '__main__':
    main()
