import re

def process_html(html):
    # 1. Remove strong/b tags that WRAP an anchor tag
    changed = True
    while changed:
        new_html = re.sub(
            r'<(strong|b)[^>]*>(\s*<a\b[^>]*>.*?</a>\s*)</\1>',
            r'\2',
            html,
            flags=re.DOTALL | re.IGNORECASE
        )
        if new_html == html:
            changed = False
        html = new_html

    # 2. Process all anchor tags to remove inline font-weight and internal strong/b tags
    def process_anchor(match):
        a_tag = match.group(0)
        
        def process_style(style_match):
            style_content = style_match.group(1)
            
            # 1. Change color to black
            new_style_content = re.sub(
                r'(?<!-)\bcolor\s*:\s*[^;]+;?', 
                'color: #000000;', 
                style_content, 
                flags=re.IGNORECASE
            )
            
            # 2. Remove font-weight declarations (bold, 600-900)
            new_style_content = re.sub(
                r'font-weight\s*:\s*(?:bold|600|700|800|900)\s*;?', 
                '', 
                new_style_content, 
                flags=re.IGNORECASE
            )
            return f'style="{new_style_content}"'
        
        a_tag = re.sub(r'style="([^"]*)"', process_style, a_tag, flags=re.IGNORECASE)
        a_tag = re.sub(r"style='([^']*)'", process_style, a_tag, flags=re.IGNORECASE)

        # b) Remove strong/b tags INSIDE the anchor tag
        a_tag = re.sub(r'</?(strong|b)[^>]*>', '', a_tag, flags=re.IGNORECASE)
        
        return a_tag

    # Match all anchor tags
    html = re.sub(
        r'<a\b[^>]*>.*?</a>',
        process_anchor,
        html,
        flags=re.DOTALL | re.IGNORECASE
    )

    return html

def test():
    tests = [
        # Example 1
        (
            '''<a href="...">\n<strong>\nRestaurants in Vithal Udyognagar\n</strong>\n</a>''',
            '''<a href="...">\n\nRestaurants in Vithal Udyognagar\n\n</a>'''
        ),
        # Example 2
        (
            '''<strong>\n<a href="...">\nRestaurants in Vithal Udyognagar\n</a>\n</strong>''',
            '''\n<a href="...">\nRestaurants in Vithal Udyognagar\n</a>\n'''
        ),
        # Example 3
        (
            '''<a\nhref="..."\nstyle="color:#D4A853;font-weight:600;text-decoration:none;">\nRestaurants in Vithal Udyognagar\n</a>''',
            '''<a\nhref="..."\nstyle="color: #000000;text-decoration:none;">\nRestaurants in Vithal Udyognagar\n</a>'''
        ),
        # Example 4 (Other styles, multiple wrappers)
        (
            '''<b><strong><a href="#" style="font-weight: 700; color: red;"><b>Click</b> here</a></strong></b>''',
            '''<a href="#" style=" color: #000000;">Click here</a>'''
        ),
        # Make sure NOT to touch strong tags outside anchor
        (
            '''<p><strong>Do not change this</strong></p><a href="#"><strong>Change this</strong></a>''',
            '''<p><strong>Do not change this</strong></p><a href="#">Change this</a>'''
        )
    ]

    for i, (before, expected_after) in enumerate(tests, 1):
        after = process_html(before)
        if after == expected_after:
            print(f"Test {i} PASSED")
        else:
            print(f"Test {i} FAILED")
            print("EXPECTED:")
            print(repr(expected_after))
            print("GOT:")
            print(repr(after))

if __name__ == "__main__":
    test()
