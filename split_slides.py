#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Split PPTX into individual slides and convert each to PNG
"""
import subprocess
import os
from pptx import Presentation
from pptx.util import Inches, Pt
from copy import deepcopy

src_path = "/workspace/github/mateyes/test/20261202/海贼铜像与熊本复兴.pptx"
out_dir = "/workspace/github/mateyes/test/20261202/images"

# Ensure output directory exists
os.makedirs(out_dir, exist_ok=True)

prs = Presentation(src_path)
total_slides = len(prs.slides)

print(f"Total slides: {total_slides}")

# Create a new presentation with same dimensions for each slide
from pptx.oxml.ns import qn
from lxml import etree

# For each slide, create a new presentation with just that slide
for i, slide in enumerate(prs.slides):
    slide_num = i + 1
    print(f"Processing slide {slide_num}/{total_slides}...")
    
    # Create a new presentation with same dimensions
    new_prs = Presentation()
    new_prs.slide_width = prs.slide_width
    new_prs.slide_height = prs.slide_height
    
    # Use blank layout
    blank_layout = new_prs.slide_layouts[6]
    
    # Add a new blank slide
    new_slide = new_prs.slides.add_slide(blank_layout)
    
    # Copy background
    if slide.background.fill.type is not None:
        bg = new_slide.background
        bg.fill.solid()
        bg.fill.fore_color.rgb = slide.background.fill.fore_color.rgb
    
    # Copy all shapes from original slide to new slide
    for shape in slide.shapes:
        el = deepcopy(shape._element)
        new_slide.shapes._spTree.append(el)
    
    # Save individual slide as PPTX
    temp_name = f"slide_{slide_num:02d}.pptx"
    temp_path = os.path.join(out_dir, temp_name)
    new_prs.save(temp_path)
    
    # Convert to PNG using LibreOffice
    result = subprocess.run(
        ['libreoffice', '--headless', '--convert-to', 'png', '--outdir', out_dir, temp_path],
        capture_output=True, text=True
    )
    
    # Rename the output image
    png_name = f"slide_{slide_num:02d}.png"
    old_png = os.path.join(out_dir, f"slide_{slide_num:02d}.png")
    
    # Clean up temp PPTX
    os.remove(temp_path)
    
    if os.path.exists(old_png):
        print(f"  -> Saved: {png_name} ({os.path.getsize(old_png)} bytes)")
    else:
        print(f"  WARNING: Image not created for slide {slide_num}")

# Remove the single combined image if it exists
combined_png = os.path.join(out_dir, "海贼铜像与熊本复兴.png")
if os.path.exists(combined_png):
    os.remove(combined_png)

print("\nDone! All slides converted to individual PNG images.")

# List final results
files = sorted(os.listdir(out_dir))
print(f"\nFiles in {out_dir}:")
for f in files:
    print(f"  {f}")
