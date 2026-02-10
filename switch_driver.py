"""
Switch between standard and undetected ChromeDriver
Run this to fix WinError 193
"""

import os
import shutil

print("=" * 60)
print("ChromeDriver Version Switcher")
print("=" * 60)
print()

src_dir = os.path.join(os.path.dirname(__file__), 'src')
standard_driver = os.path.join(src_dir, 'selenium_driver.py')
undetected_driver = os.path.join(src_dir, 'selenium_driver_undetected.py')
backup_driver = os.path.join(src_dir, 'selenium_driver_standard_backup.py')

print("This will switch to undetected-chromedriver to fix version issues.")
print()
print("Options:")
print("  1. Switch to undetected-chromedriver (recommended for Windows)")
print("  2. Restore original driver")
print("  3. Cancel")
print()

choice = input("Enter choice (1-3): ").strip()

if choice == '1':
    # Backup original
    if os.path.exists(standard_driver) and not os.path.exists(backup_driver):
        shutil.copy2(standard_driver, backup_driver)
        print(f"✓ Backed up original to: selenium_driver_standard_backup.py")
    
    # Copy undetected version
    if os.path.exists(undetected_driver):
        shutil.copy2(undetected_driver, standard_driver)
        print(f"✓ Switched to undetected-chromedriver")
        print()
        print("Now run:")
        print("  python src/main.py data/input/sample_leads.csv")
    else:
        print("✗ Error: selenium_driver_undetected.py not found")

elif choice == '2':
    # Restore original
    if os.path.exists(backup_driver):
        shutil.copy2(backup_driver, standard_driver)
        print(f"✓ Restored original drive`r")
    else:
        print("✗ No backup found")

else:
    print("Cancelled")

print()