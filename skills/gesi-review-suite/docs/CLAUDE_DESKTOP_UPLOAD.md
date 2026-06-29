# Uploading GESI Review Suite to Claude Desktop

**Version:** 1.0.0
**Prepared by:** Eyekyam Risk Resolutions
**Audience:** programme staff, MEAL officers, gender analysts
**Diataxis type:** how-to

---

This guide explains how to package and upload the GESI Review Suite to Claude Desktop as a Claude Skill bundle. Follow these steps before running any reviews on Claude Desktop.

---

## Prerequisites

- Claude Desktop installed (version that supports Claude Skills)
- A Claude subscription that includes Claude Skills support
- The GESI Review Suite bundle extracted on your local machine

---

## Step 1: Verify Your Package is Clean

Before creating the upload package, run the package validation script to confirm the bundle is free of session data and ready to distribute:

```bash
python3 gesi-review-suite/scripts/zip_package_check.py gesi-review-suite
```

This script checks that all required files and directories are present, schemas are valid, skill loadability is confirmed, and no runtime workspace data is present inside the package.

> **Warning:** Do not include the workspace/ directory or any session data when uploading. The zip_package_check.py script will hard-fail (exit code 2) if it detects session data inside the package. Remove all workspace/ directories from the bundle before zipping.

---

## Step 2: Create the ZIP File

From the directory containing the extracted GESI Review Suite:

```bash
zip -r gesi-review-suite.zip gesi-review-suite/
```

This creates a file called `gesi-review-suite.zip` containing the entire bundle.

Do not rename the inner folder from `gesi-review-suite/` — the upload process requires the folder to have this exact name.

---

## Step 3: Upload to Claude Desktop

1. Open Claude Desktop.
2. Go to **Settings** (gear icon or menu).
3. Find the **Skills** or **Extensions** section.
4. Select **Upload Skill Package** or **Add Skill**.
5. Browse to and select the `gesi-review-suite.zip` file.
6. Confirm the upload.

The skill will be verified and added to your Claude Desktop skill list as `gesi-review-suite`.

---

## Step 4: Verify the Upload

After uploading, verify that the skill bundle loaded correctly by checking the skills list in Claude Desktop. The skill should appear as `gesi-review-suite`.

To verify the installation, open a new Claude Desktop conversation and type the activation phrase for the GESI Review Suite. The orchestrator should greet you and begin the intake questionnaire.

---

## Step 5: Run the Install Check

After uploading, run the guided install check to verify your Python environment is ready:

```bash
python3 gesi-review-suite/scripts/setup_check.py
```

This confirms your Python version, checks that all required packages are installed, and reports any missing dependencies. If packages are missing, the script will indicate which ones need to be installed.

> **Note:** The GESI Review Suite requires Python 3.12 or higher and the packages listed in requirements.txt. If you do not have Python 3.12, download and install it before proceeding.

---

## Step 6: Update the Bundle

When a new version of the GESI Review Suite is released:

1. Download the new version and extract it.
2. Run `zip_package_check.py` on the new bundle before uploading.
3. Upload the new ZIP file to Claude Desktop following the steps above.
4. The new version will replace the previous version in your skills list.

---

## Troubleshooting Upload Errors

**The skill does not appear in the skills list after upload:**
Check that the ZIP file was created from the correct directory and that the inner folder is named `gesi-review-suite/` (not `gesi-review-suite-v1/` or any other name). Claude Desktop expects the exact folder name `gesi-review-suite/`.

**The package check fails with exit code 2:**
Session workspace data was detected inside the bundle. Remove all `workspace/<session-id>/` directories from the extracted bundle folder before re-zipping. Run `zip_package_check.py` again to confirm the package is clean before uploading.

**The package check reports a missing schema or skill file:**
The bundle may have been corrupted or incompletely extracted. Re-extract the bundle from the original ZIP and try again.

---

*Prepared by Eyekyam Risk Resolutions. Draft for human review.*
