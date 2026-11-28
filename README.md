# Java developer profile matcher

Compare the repository's resume with the Java backend developer profile:

```bash
python3 match_profile.py
```

The script reads `Sateesh_Meena_ATS_Resume.docx` and `job_description.txt` by default. You can provide a different resume and job description (plain UTF-8 text or a `.docx` resume):

```bash
python3 match_profile.py path/to/resume.docx path/to/job_description.txt
```

It reports TF-IDF text similarity, recognized skill coverage, and skills that were not detected. The script uses only the Python standard library. The score is a screening aid, not a hiring decision; review the resume and job requirements directly.
