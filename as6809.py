#!/usr/bin/env python3
"""
Simple 6809 Assembler in Python
Supports basic instructions and S19 output format
"""

import sys
import re

# 6809 Instruction Set (opcode tables)
# Format: instruction -> { addressing_mode: (opcode_bytes, size) }

INHERENT = {
    'NOP':  0x12, 'SYNC': 0x13, 'DAA':  0x19, 'SEX':  0x1D,
    'RTS':  0x39, 'ABX':  0x3A, 'RTI':  0x3B, 'MUL':  0x3D,
    'SWI':  0x3F, 'NEGA': 0x40, 'COMA': 0x43, 'LSRA': 0x44,
    'RORA': 0x46, 'ASRA': 0x47, 'ASLA': 0x48, 'LSLA': 0x48,
    'ROLA': 0x49, 'DECA': 0x4A, 'INCA': 0x4C, 'TSTA': 0x4D,
    'CLRA': 0x4F, 'NEGB': 0x50, 'COMB': 0x53, 'LSRB': 0x54,
    'RORB': 0x56, 'ASRB': 0x57, 'ASLB': 0x58, 'LSLB': 0x58,
    'ROLB': 0x59, 'DECB': 0x5A, 'INCB': 0x5C, 'TSTB': 0x5D,
    'CLRB': 0x5F,
}

# Immediate mode instructions (8-bit operand)
IMM8 = {
    'LDA':  0x86, 'LDB':  0xC6, 'CMPA': 0x81, 'CMPB': 0xC1,
    'SUBA': 0x80, 'SUBB': 0xC0, 'ADDA': 0x8B, 'ADDB': 0xCB,
    'ADCA': 0x89, 'ADCB': 0xC9, 'SBCA': 0x82, 'SBCB': 0xC2,
    'ANDA': 0x84, 'ANDB': 0xC4, 'ORA':  0x8A, 'ORB':  0xCA,
    'EORA': 0x88, 'EORB': 0xC8, 'BITA': 0x85, 'BITB': 0xC5,
    'ANDCC': 0x1C, 'ORCC': 0x1A,
}

# Immediate mode instructions (16-bit operand)
IMM16 = {
    'LDD':  0xCC, 'LDX':  0x8E, 'LDY':  (0x10, 0x8E), 'LDU':  0xCE, 'LDS':  (0x10, 0xCE),
    'CMPD': (0x10, 0x83), 'CMPX': 0x8C, 'CMPY': (0x10, 0x8C), 'CMPU': (0x11, 0x83), 'CMPS': (0x11, 0x8C),
    'SUBD': 0x83, 'ADDD': 0xC3,
}

# Direct mode (8-bit address, uses DP register)
DIRECT = {
    'LDA':  0x96, 'LDB':  0xD6, 'LDD':  0xDC, 'LDX':  0x9E, 'LDU':  0xDE,
    'STA':  0x97, 'STB':  0xD7, 'STD':  0xDD, 'STX':  0x9F, 'STU':  0xDF,
    'CMPA': 0x91, 'CMPB': 0xD1, 'CMPD': (0x10, 0x93), 'CMPX': 0x9C,
    'ADDA': 0x9B, 'ADDB': 0xDB, 'ADDD': 0xD3,
    'SUBA': 0x90, 'SUBB': 0xD0, 'SUBD': 0x93,
    'ANDA': 0x94, 'ANDB': 0xD4, 'ORA':  0x9A, 'ORB':  0xDA,
    'EORA': 0x98, 'EORB': 0xD8,
    'JSR':  0x9D, 'JMP':  0x0E,
    'NEG':  0x00, 'COM':  0x03, 'LSR':  0x04, 'ROR':  0x06,
    'ASR':  0x07, 'ASL':  0x08, 'LSL':  0x08, 'ROL':  0x09,
    'DEC':  0x0A, 'INC':  0x0C, 'TST':  0x0D, 'CLR':  0x0F,
}

# Extended mode (16-bit address)
EXTENDED = {
    'LDA':  0xB6, 'LDB':  0xF6, 'LDD':  0xFC, 'LDX':  0xBE, 'LDY':  (0x10, 0xBE), 'LDU':  0xFE, 'LDS':  (0x10, 0xFE),
    'STA':  0xB7, 'STB':  0xF7, 'STD':  0xFD, 'STX':  0xBF, 'STY':  (0x10, 0xBF), 'STU':  0xFF, 'STS':  (0x10, 0xFF),
    'CMPA': 0xB1, 'CMPB': 0xF1, 'CMPD': (0x10, 0xB3), 'CMPX': 0xBC, 'CMPY': (0x10, 0xBC),
    'ADDA': 0xBB, 'ADDB': 0xFB, 'ADDD': 0xF3,
    'SUBA': 0xB0, 'SUBB': 0xF0, 'SUBD': 0xB3,
    'ANDA': 0xB4, 'ANDB': 0xF4, 'ORA':  0xBA, 'ORB':  0xFA,
    'EORA': 0xB8, 'EORB': 0xF8,
    'JSR':  0xBD, 'JMP':  0x7E,
    'NEG':  0x70, 'COM':  0x73, 'LSR':  0x74, 'ROR':  0x76,
    'ASR':  0x77, 'ASL':  0x78, 'LSL':  0x78, 'ROL':  0x79,
    'DEC':  0x7A, 'INC':  0x7C, 'TST':  0x7D, 'CLR':  0x7F,
}

# Branch instructions (relative)
BRANCH_SHORT = {
    'BRA':  0x20, 'BRN':  0x21, 'BHI':  0x22, 'BLS':  0x23,
    'BCC':  0x24, 'BHS':  0x24, 'BCS':  0x25, 'BLO':  0x25,
    'BNE':  0x26, 'BEQ':  0x27, 'BVC':  0x28, 'BVS':  0x29,
    'BPL':  0x2A, 'BMI':  0x2B, 'BGE':  0x2C, 'BLT':  0x2D,
    'BGT':  0x2E, 'BLE':  0x2F, 'BSR':  0x8D,
}

BRANCH_LONG = {
    'LBRA': 0x16, 'LBRN': (0x10, 0x21), 'LBHI': (0x10, 0x22), 'LBLS': (0x10, 0x23),
    'LBCC': (0x10, 0x24), 'LBHS': (0x10, 0x24), 'LBCS': (0x10, 0x25), 'LBLO': (0x10, 0x25),
    'LBNE': (0x10, 0x26), 'LBEQ': (0x10, 0x27), 'LBVC': (0x10, 0x28), 'LBVS': (0x10, 0x29),
    'LBPL': (0x10, 0x2A), 'LBMI': (0x10, 0x2B), 'LBGE': (0x10, 0x2C), 'LBLT': (0x10, 0x2D),
    'LBGT': (0x10, 0x2E), 'LBLE': (0x10, 0x2F), 'LBSR': 0x17,
}

# TFR/EXG register encoding
REGS = {
    'D': 0x0, 'X': 0x1, 'Y': 0x2, 'U': 0x3, 'S': 0x4, 'PC': 0x5,
    'A': 0x8, 'B': 0x9, 'CC': 0xA, 'DP': 0xB,
}

# Push/Pull register masks
STACK_REGS = {
    'CC': 0x01, 'A': 0x02, 'B': 0x04, 'DP': 0x08,
    'X': 0x10, 'Y': 0x20, 'U': 0x40, 'S': 0x40, 'PC': 0x80,
    'D': 0x06,  # A + B
}


class Assembler:
    def __init__(self):
        self.symbols = {}
        self.code = []  # List of (address, bytes)
        self.pc = 0
        self.origin = 0
        self.lines = []
        self.pass_num = 1
        self.listing = []

    def parse_value(self, s):
        """Parse a numeric value (hex, decimal, binary, or label)"""
        s = s.strip()
        if s.startswith('$'):
            return int(s[1:], 16)
        elif s.startswith('%'):
            return int(s[1:], 2)
        elif s.startswith("'") and len(s) >= 2:
            return ord(s[1])
        elif s.isdigit() or (s[0] == '-' and s[1:].isdigit()):
            return int(s)
        elif s.upper() in self.symbols:
            return self.symbols[s.upper()]
        else:
            if self.pass_num == 1:
                return 0  # Placeholder for first pass
            raise ValueError(f"Unknown symbol: {s}")

    def emit(self, *bytes_list):
        """Emit bytes at current PC"""
        for b in bytes_list:
            if isinstance(b, tuple):
                for byte in b:
                    self.code.append((self.pc, byte & 0xFF))
                    self.pc += 1
            else:
                self.code.append((self.pc, b & 0xFF))
                self.pc += 1

    def emit_opcode(self, opcode):
        """Emit opcode (may be 1 or 2 bytes)"""
        if isinstance(opcode, tuple):
            for b in opcode:
                self.emit(b)
        else:
            self.emit(opcode)

    def opcode_size(self, opcode):
        """Return size of opcode in bytes"""
        if isinstance(opcode, tuple):
            return len(opcode)
        return 1

    def assemble_line(self, line):
        """Assemble a single line"""
        original = line

        # Remove comments
        if ';' in line:
            line = line[:line.index(';')]
        line = line.strip()
        if not line:
            return

        # All known mnemonics (for label detection)
        ALL_MNEMONICS = set(INHERENT.keys()) | set(IMM8.keys()) | set(IMM16.keys()) | \
                        set(DIRECT.keys()) | set(EXTENDED.keys()) | set(BRANCH_SHORT.keys()) | \
                        set(BRANCH_LONG.keys()) | {'TFR', 'EXG', 'PSHS', 'PULS', 'PSHU', 'PULU',
                        'LEA', 'LEAX', 'LEAY', 'LEAU', 'LEAS', 'ORG', 'EQU', 'FCB', 'FCC', 'FDB', 'RMB', 'END'}

        # Check for label
        label = None
        # Only treat as label:instruction if colon appears early (before any quotes or complex operands)
        # Check first word for colon suffix (e.g., "LABEL:")
        first_word = line.split()[0] if line.split() else ""
        if first_word.endswith(':'):
            label = first_word[:-1].upper()
            line = line[len(first_word):].strip()
            if self.pass_num == 1:
                self.symbols[label] = self.pc
        elif line[0].isalpha():
            # Check if first word could be a label (no colon style)
            # Split preserving the rest of line properly
            parts = line.split(None, 1)
            first = parts[0].upper()
            if first not in ALL_MNEMONICS:
                label = first
                line = parts[1] if len(parts) > 1 else ''
                if self.pass_num == 1:
                    self.symbols[label] = self.pc

        if not line:
            return

        # Parse instruction and operand
        parts = line.split(None, 1)
        mnemonic = parts[0].upper()
        operand = parts[1].strip() if len(parts) > 1 else ''

        # Handle directives
        if mnemonic == 'ORG':
            self.pc = self.parse_value(operand)
            self.origin = self.pc
            return

        if mnemonic == 'EQU':
            if label and self.pass_num == 1:
                self.symbols[label] = self.parse_value(operand)
            return

        if mnemonic == 'FCB':
            # Define constant byte(s)
            for val in operand.split(','):
                self.emit(self.parse_value(val.strip()) & 0xFF)
            return

        if mnemonic == 'FDB':
            # Define constant word(s)
            for val in operand.split(','):
                v = self.parse_value(val.strip())
                self.emit((v >> 8) & 0xFF, v & 0xFF)
            return

        if mnemonic == 'FCC':
            # Define character string - find the delimiter
            operand = operand.strip()
            if len(operand) >= 2:
                delim = operand[0]  # Use first character as delimiter
                # Find matching end delimiter
                end_idx = operand.find(delim, 1)
                if end_idx > 0:
                    for c in operand[1:end_idx]:
                        self.emit(ord(c))
            return

        if mnemonic == 'RMB':
            # Reserve memory bytes
            self.pc += self.parse_value(operand)
            return

        if mnemonic == 'END':
            return

        # Handle inherent mode
        if mnemonic in INHERENT:
            self.emit(INHERENT[mnemonic])
            return

        # Handle TFR/EXG
        if mnemonic in ['TFR', 'EXG']:
            regs = [r.strip().upper() for r in operand.split(',')]
            if len(regs) == 2 and regs[0] in REGS and regs[1] in REGS:
                opcode = 0x1F if mnemonic == 'TFR' else 0x1E
                self.emit(opcode, (REGS[regs[0]] << 4) | REGS[regs[1]])
            return

        # Handle PSHS/PULS/PSHU/PULU
        if mnemonic in ['PSHS', 'PULS', 'PSHU', 'PULU']:
            opcodes = {'PSHS': 0x34, 'PULS': 0x35, 'PSHU': 0x36, 'PULU': 0x37}
            mask = 0
            for r in operand.split(','):
                r = r.strip().upper()
                if r in STACK_REGS:
                    mask |= STACK_REGS[r]
            self.emit(opcodes[mnemonic], mask)
            return

        # Handle LEA instructions
        if mnemonic in ['LEAX', 'LEAY', 'LEAU', 'LEAS']:
            opcodes = {'LEAX': 0x30, 'LEAY': 0x31, 'LEAS': 0x32, 'LEAU': 0x33}
            self.emit(opcodes[mnemonic])
            # Parse indexed operand
            self.assemble_indexed(operand, opcode_size=1)
            return

        # Handle branches
        if mnemonic in BRANCH_SHORT:
            target = self.parse_value(operand)
            self.emit(BRANCH_SHORT[mnemonic])
            offset = target - (self.pc + 1)
            if offset < -128 or offset > 127:
                if self.pass_num == 2:
                    print(f"Warning: Branch out of range at {self.pc:04X}")
            self.emit(offset & 0xFF)
            return

        if mnemonic in BRANCH_LONG:
            target = self.parse_value(operand)
            opcode = BRANCH_LONG[mnemonic]
            self.emit_opcode(opcode)
            offset = target - (self.pc + 2)
            self.emit((offset >> 8) & 0xFF, offset & 0xFF)
            return

        # Determine addressing mode
        if operand.startswith('#'):
            # Immediate mode
            value = self.parse_value(operand[1:])
            if mnemonic in IMM8:
                self.emit(IMM8[mnemonic], value & 0xFF)
            elif mnemonic in IMM16:
                opcode = IMM16[mnemonic]
                self.emit_opcode(opcode)
                self.emit((value >> 8) & 0xFF, value & 0xFF)
            return

        if operand.startswith('<'):
            # Direct mode
            value = self.parse_value(operand[1:])
            if mnemonic in DIRECT:
                opcode = DIRECT[mnemonic]
                self.emit_opcode(opcode)
                self.emit(value & 0xFF)
            return

        if operand.startswith('>') or operand:
            # Extended mode (or default for labels)
            addr_str = operand[1:] if operand.startswith('>') else operand

            # Check for indexed mode
            if ',' in addr_str:
                self.assemble_indexed_instruction(mnemonic, addr_str)
                return

            value = self.parse_value(addr_str)
            if mnemonic in EXTENDED:
                opcode = EXTENDED[mnemonic]
                self.emit_opcode(opcode)
                self.emit((value >> 8) & 0xFF, value & 0xFF)
            return

    def assemble_indexed(self, operand, opcode_size=1):
        """Assemble indexed addressing mode postbyte (simplified)"""
        # Very basic indexed mode support
        operand_upper = operand.strip().upper()

        # Constant offset from register: n,R or ,R
        regs = {'X': 0x00, 'Y': 0x20, 'U': 0x40, 'S': 0x60}

        if ',' in operand_upper:
            parts = operand_upper.split(',')
            offset_part = parts[0].strip()
            reg_part = parts[1].strip()

            # Handle PC-relative (label,PCR)
            if reg_part == 'PCR' or reg_part == 'PC':
                # Get original operand for symbol lookup (preserving case)
                orig_parts = operand.split(',')
                label = orig_parts[0].strip().upper()
                target = self.parse_value(label)
                # Always use 16-bit PC-relative to avoid forward reference sizing issues
                # postbyte=0x8D, then 2 offset bytes. PC points after all 3 bytes.
                pc_after_16bit = self.pc + 3  # postbyte + 2 byte offset
                offset_16bit = target - pc_after_16bit
                self.emit(0x8D, (offset_16bit >> 8) & 0xFF, offset_16bit & 0xFF)  # 16-bit PC relative
                return

            # Handle ,R++ or ,R+
            if reg_part.endswith('++'):
                reg = reg_part[:-2]
                if reg in regs:
                    self.emit(0x81 | regs[reg])  # ,R++
                return
            elif reg_part.endswith('+'):
                reg = reg_part[:-1]
                if reg in regs:
                    self.emit(0x80 | regs[reg])  # ,R+
                return

            # Handle --R or -R
            if offset_part.startswith('--'):
                if reg_part in regs:
                    self.emit(0x83 | regs[reg_part])  # ,--R
                return
            elif offset_part == '-':
                if reg_part in regs:
                    self.emit(0x82 | regs[reg_part])  # ,-R
                return

            # Handle offset,R
            if reg_part in regs:
                if not offset_part:
                    self.emit(0x84 | regs[reg_part])  # 0,R
                else:
                    offset = self.parse_value(offset_part)
                    if -16 <= offset <= 15:
                        self.emit((offset & 0x1F) | regs[reg_part])  # 5-bit offset
                    elif -128 <= offset <= 127:
                        self.emit(0x88 | regs[reg_part], offset & 0xFF)  # 8-bit offset
                    else:
                        self.emit(0x89 | regs[reg_part], (offset >> 8) & 0xFF, offset & 0xFF)  # 16-bit offset

    def assemble_indexed_instruction(self, mnemonic, operand):
        """Assemble instruction with indexed addressing"""
        # Indexed mode opcodes (base from extended, subtract 0x10)
        indexed = {
            'LDA':  0xA6, 'LDB':  0xE6, 'LDD':  0xEC, 'LDX':  0xAE, 'LDY':  (0x10, 0xAE), 'LDU':  0xEE,
            'STA':  0xA7, 'STB':  0xE7, 'STD':  0xED, 'STX':  0xAF, 'STY':  (0x10, 0xAF), 'STU':  0xEF,
            'CMPA': 0xA1, 'CMPB': 0xE1, 'CMPX': 0xAC,
            'ADDA': 0xAB, 'ADDB': 0xEB, 'ADDD': 0xE3,
            'SUBA': 0xA0, 'SUBB': 0xE0, 'SUBD': 0xA3,
            'ANDA': 0xA4, 'ANDB': 0xE4, 'ORA':  0xAA, 'ORB':  0xEA,
            'EORA': 0xA8, 'EORB': 0xE8,
            'JSR':  0xAD, 'JMP':  0x6E,
            'NEG':  0x60, 'COM':  0x63, 'LSR':  0x64, 'ROR':  0x66,
            'ASR':  0x67, 'ASL':  0x68, 'LSL':  0x68, 'ROL':  0x69,
            'DEC':  0x6A, 'INC':  0x6C, 'TST':  0x6D, 'CLR':  0x6F,
        }

        if mnemonic in indexed:
            opcode = indexed[mnemonic]
            self.emit_opcode(opcode)
            self.assemble_indexed(operand)

    def assemble(self, source):
        """Two-pass assembly"""
        self.lines = source.split('\n')

        # Pass 1: collect symbols
        self.pass_num = 1
        self.pc = 0
        self.code = []
        for line in self.lines:
            try:
                self.assemble_line(line)
            except Exception as e:
                pass  # Ignore errors in pass 1

        # Pass 2: generate code
        self.pass_num = 2
        self.pc = self.origin if self.origin else 0
        self.code = []
        for i, line in enumerate(self.lines):
            try:
                self.assemble_line(line)
            except Exception as e:
                print(f"Error on line {i+1}: {e}")
                print(f"  {line}")

        return self.code

    def generate_s19(self):
        """Generate Motorola S-record format output"""
        if not self.code:
            return ""

        lines = []

        # Group bytes by address
        bytes_dict = {}
        for addr, byte in self.code:
            bytes_dict[addr] = byte

        if not bytes_dict:
            return ""

        # Get address range
        min_addr = min(bytes_dict.keys())
        max_addr = max(bytes_dict.keys())

        # Generate S1 records (16-bit address)
        addr = min_addr
        while addr <= max_addr:
            # Collect up to 16 bytes per record
            data = []
            start = addr
            while addr <= max_addr and len(data) < 16:
                if addr in bytes_dict:
                    data.append(bytes_dict[addr])
                    addr += 1
                else:
                    break

            if not data:
                addr += 1
                continue

            # S1 record: S1 + count + address(2) + data + checksum
            count = len(data) + 3  # data + 2 address bytes + checksum
            record = [count, (start >> 8) & 0xFF, start & 0xFF] + data
            checksum = (~sum(record)) & 0xFF
            record.append(checksum)

            line = 'S1' + ''.join(f'{b:02X}' for b in record)
            lines.append(line)

        # S9 record (end of file with start address)
        start_addr = self.origin if self.origin else min_addr
        count = 3  # 2 address bytes + checksum
        record = [count, (start_addr >> 8) & 0xFF, start_addr & 0xFF]
        checksum = (~sum(record)) & 0xFF
        record.append(checksum)
        lines.append('S9' + ''.join(f'{b:02X}' for b in record))

        return '\n'.join(lines)

    def generate_listing(self, source):
        """Generate assembly listing"""
        listing = []
        self.lines = source.split('\n')

        # Reset and do another pass for listing
        self.pass_num = 2
        self.pc = 0
        self.code = []

        for i, line in enumerate(self.lines):
            start_pc = self.pc
            start_code_len = len(self.code)

            try:
                self.assemble_line(line)
            except:
                pass

            # Get bytes generated
            new_bytes = self.code[start_code_len:]
            if new_bytes:
                hex_bytes = ' '.join(f'{b:02X}' for _, b in new_bytes[:4])
                listing.append(f"{start_pc:04X}  {hex_bytes:<12} {line}")
            else:
                listing.append(f"                    {line}")

        return '\n'.join(listing)


def main():
    if len(sys.argv) < 2:
        print("Usage: as6809.py <source.asm> [-l s19] [-o output]")
        sys.exit(1)

    source_file = sys.argv[1]
    output_format = 's19'
    output_file = None

    # Parse arguments
    i = 2
    while i < len(sys.argv):
        if sys.argv[i] == '-l':
            output_format = sys.argv[i + 1] if i + 1 < len(sys.argv) else 's19'
            i += 2
        elif sys.argv[i] == '-o':
            output_file = sys.argv[i + 1] if i + 1 < len(sys.argv) else None
            i += 2
        else:
            i += 1

    # Read source
    with open(source_file, 'r') as f:
        source = f.read()

    # Assemble
    asm = Assembler()
    asm.assemble(source)

    # Generate output
    base_name = source_file.rsplit('.', 1)[0]

    # S19 output
    s19 = asm.generate_s19()
    s19_file = output_file or f"{base_name}.s19"
    with open(s19_file, 'w') as f:
        f.write(s19 + '\n')
    print(f"Generated: {s19_file}")

    # Listing output
    listing = asm.generate_listing(source)
    lst_file = f"{base_name}.lst"
    with open(lst_file, 'w') as f:
        f.write(listing + '\n')
    print(f"Generated: {lst_file}")

    print(f"Symbols: {asm.symbols}")


if __name__ == '__main__':
    main()
