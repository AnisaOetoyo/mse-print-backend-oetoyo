"""Duplicate-check design notes.

Backend should check two things:
1. History duplicate: certificate number already exists in DB / already printed.
2. Batch duplicate: same certificate number appears more than once in current request.

Suggested response categories:
- non_duplicates
- duplicates
"""
