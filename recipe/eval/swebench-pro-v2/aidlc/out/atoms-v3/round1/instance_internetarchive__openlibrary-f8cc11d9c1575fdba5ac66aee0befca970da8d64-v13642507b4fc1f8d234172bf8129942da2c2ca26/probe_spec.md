## Title: Open Textbook Library records must convert to Open Library import records

## Description
Open Library currently lacks a defined way to turn Open Textbook Library textbook records into the import record shape used when adding works to the catalog. Textbook entries from that source cannot be represented consistently without this conversion.

A single conversion routine must accept one Open Textbook Library record (a dictionary) and return the corresponding Open Library import record (a dictionary). Each record needs a stable external identifier and a source reference. When the source provides them, the import record also includes the book's heading, its linguistic code, its summary blurb, subject names, publisher names, publication year (from copyright year), ISBN-10, ISBN-13, and Library of Congress call numbers taken from subject call numbers when present.

People linked to a textbook must be classified correctly: people credited with writing the work or flagged as its main creator are listed as the work's writers, with display names built from whatever name parts exist; everyone else is listed as a named credit, not as a writer.
