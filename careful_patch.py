with open('research/ccpf/rdce.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Find the RESET processing section and add debug
new_lines = []
in_reset_block = False
brace_count = 0

for i, line in enumerate(lines):
    new_lines.append(line)
    
    # Detect start of RESET processing
    if 'elif operation == "RESET":' in line:
        in_reset_block = True
        # Add debug after the elif line
        indent = len(line) - len(line.lstrip())
        debug_line = ' ' * (indent + 4) + 'import sys\n'
        debug_line += ' ' * (indent + 4) + 'print(f"DEBUG RESET START: hop={hop_num}, prod.key={prod.key}, prod.op={prod.operation}", file=sys.stderr)\n'
        new_lines.append(debug_line)
    
    # Track braces to find end of RESET block
    if in_reset_block:
        brace_count += line.count('{') - line.count('}')
        # Find the end of the RESET block (when we return to same indentation as elif)
        if brace_count <= 0 and line.strip() and not line.startswith(' ' * 16):
            in_reset_block = False

with open('research/ccpf/rdce.py', 'w', encoding='utf-8') as f:
    f.writelines(new_lines)

print('Added debug to RESET processing')