from PIL import Image, ImageDraw, ImageFont
import os

def create_image():
    # Create white image
    img = Image.new('RGB', (400, 200), color='white')
    d = ImageDraw.Draw(img)
    
    # Add text
    text = "Receipt\nDate: 2023-10-27\nTotal: $123.45"
    
    # Use default font
    # Try to load a font, otherwise default
    try:
        font = ImageFont.truetype("arial.ttf", 20)
    except IOError:
        font = ImageFont.load_default()

    d.text((10,10), text, fill=(0,0,0), font=font)
    
    img.save('test_receipt.png')
    print("Created test_receipt.png")

if __name__ == "__main__":
    create_image()
