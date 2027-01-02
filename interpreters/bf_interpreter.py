#!/usr/bin/env python3
"""
Pure Python Brainfuck Interpreter
A minimalist interpreter for the ultimate minimalist language
"""

import argparse
import codecs
import sys
from typing import List, Optional


class BFStepLimitExceeded(RuntimeError):
    """Raised when a program exceeds its step budget (likely an infinite loop).

    Subclasses RuntimeError so callers using `except RuntimeError` still catch it.
    """
    pass


class BrainfuckInterpreter:
    """
    Pure implementation of a brainfuck interpreter.
    
    Brainfuck operates on:
    - An array of 30,000 byte cells (initially zero)
    - A data pointer (initially points to leftmost cell) 
    - 8 simple commands that manipulate the array and pointer
    """
    
    def __init__(self, memory_size: int = 30000, interactive: bool = False,
                 output_stream=None):
        """
        Initialize the brainfuck machine.
        
        Args:
            memory_size: Size of memory tape (default 30,000 cells)
            interactive: Read from stdin when input buffer is exhausted
            output_stream: Text stream that is sent each character as soon as the
                program outputs it (default: output is only collected and returned)
        """
        self.memory_size = memory_size
        self.interactive = interactive
        self.output_stream = output_stream
        self.reset()
    
    def reset(self):
        """Reset the machine to initial state."""
        self.memory = [0] * self.memory_size
        self.pointer = 0
        self.instruction_pointer = 0
        self.bracket_map = {}
        self.output = []
        self.input_buffer = []
        self.instruction_count = 0
        # Turns output bytes into text for output_stream, one whole character at a time.
        self._stream_decoder = codecs.getincrementaldecoder('utf-8')('backslashreplace')
    
    def load_program(self, code: str) -> str:
        """
        Load and validate brainfuck program, building a bracket map for O(1) jumps.
        
        Args:
            code: Raw brainfuck code
            
        Returns:
            Cleaned code with only valid BF commands
        """
        valid_chars = set('><+-.,[]')
        cleaned = ''.join(c for c in code if c in valid_chars)
        
        # Build bracket map and validate in one pass
        stack = []
        self.bracket_map = {}
        for i, char in enumerate(cleaned):
            if char == '[':
                stack.append(i)
            elif char == ']':
                if not stack:
                    raise ValueError("Unmatched closing bracket ']'")
                j = stack.pop()
                self.bracket_map[j] = i
                self.bracket_map[i] = j
        
        if stack:
            raise ValueError("Unmatched opening bracket '['")
        
        return cleaned
    
    def set_input(self, input_data: str):
        """Set input for the program."""
        self.input_buffer = list(input_data.encode('utf-8'))
    
    def execute(self, code: str, input_data: str = "", debug: bool = False,
                max_steps: int = 10_000_000) -> str:
        """
        Execute a brainfuck program.

        Args:
            code: Brainfuck source code
            input_data: Input string for the program
            debug: Enable debug output
            max_steps: Maximum steps before raising BFStepLimitExceeded (0 = unlimited)

        Returns:
            Program output as string
        """
        self.reset()
        program = self.load_program(code)
        self.set_input(input_data)
        
        if debug:
            print(f"Executing program: {program}")
            print(f"Input: {repr(input_data)}")
        
        while self.instruction_pointer < len(program):
            command = program[self.instruction_pointer]
            self.instruction_count += 1

            if max_steps and self.instruction_count > max_steps:
                self._stream(b'', final=True)
                raise BFStepLimitExceeded(
                    f"exceeded {max_steps:,} steps -- possible infinite loop"
                )

            if debug and self.instruction_count <= 100:  # Limit debug output
                print(f"Step {self.instruction_count}: {command} | "
                      f"Ptr: {self.pointer} | "
                      f"Cell: {self.memory[self.pointer]} | "
                      f"IP: {self.instruction_pointer}")
            
            if command == '>':
                # Increment pointer
                self.pointer += 1
                if self.pointer >= self.memory_size:
                    self.pointer = 0  # Wrap around
                    
            elif command == '<':
                # Decrement pointer  
                self.pointer -= 1
                if self.pointer < 0:
                    self.pointer = self.memory_size - 1  # Wrap around
                    
            elif command == '+':
                # Increment byte at pointer
                self.memory[self.pointer] = (self.memory[self.pointer] + 1) % 256
                
            elif command == '-':
                # Decrement byte at pointer
                self.memory[self.pointer] = (self.memory[self.pointer] - 1) % 256
                
            elif command == '.':
                # Output byte at pointer
                byte_value = self.memory[self.pointer]
                self.output.append(byte_value)
                self._stream(bytes([byte_value]))
                if debug:
                    shown = chr(byte_value) if 32 <= byte_value <= 126 else f'\\x{byte_value:02x}'
                    print(f"Output: {shown}")
                    
            elif command == ',':
                if self.input_buffer:
                    self.memory[self.pointer] = self.input_buffer.pop(0)
                elif self.interactive:
                    byte = sys.stdin.buffer.read(1)
                    self.memory[self.pointer] = byte[0] if byte else 0
                else:
                    self.memory[self.pointer] = 0
                    
            elif command == '[':
                if self.memory[self.pointer] == 0:
                    self.instruction_pointer = self.bracket_map[self.instruction_pointer]
                    
            elif command == ']':
                if self.memory[self.pointer] != 0:
                    self.instruction_pointer = self.bracket_map[self.instruction_pointer]
            
            self.instruction_pointer += 1
        
        self._stream(b'', final=True)

        # Convert output to string
        result = self._decode_output()

        if debug:
            print(f"Execution completed in {self.instruction_count} steps")
            print(f"Final output: {repr(result)}")
        
        return result
    
    def execute_repl(self, code: str, input_data: str = "", max_steps: int = 10_000_000) -> str:
        """
        Execute brainfuck code while preserving machine state between calls.
        Unlike execute(), memory, pointer position, and output persist.
        """
        program = self.load_program(code)
        if input_data:
            self.input_buffer.extend(list(input_data.encode('utf-8')))

        self.instruction_pointer = 0
        self.output = []
        start_count = self.instruction_count

        while self.instruction_pointer < len(program):
            command = program[self.instruction_pointer]
            self.instruction_count += 1

            if max_steps and self.instruction_count - start_count > max_steps:
                self._stream(b'', final=True)
                raise BFStepLimitExceeded(
                    f"exceeded {max_steps:,} steps -- possible infinite loop"
                )
            
            if command == '>':
                self.pointer = (self.pointer + 1) % self.memory_size
            elif command == '<':
                self.pointer = (self.pointer - 1) % self.memory_size
            elif command == '+':
                self.memory[self.pointer] = (self.memory[self.pointer] + 1) % 256
            elif command == '-':
                self.memory[self.pointer] = (self.memory[self.pointer] - 1) % 256
            elif command == '.':
                self.output.append(self.memory[self.pointer])
                self._stream(bytes([self.memory[self.pointer]]))
            elif command == ',':
                if self.input_buffer:
                    self.memory[self.pointer] = self.input_buffer.pop(0)
                elif self.interactive:
                    byte = sys.stdin.buffer.read(1)
                    self.memory[self.pointer] = byte[0] if byte else 0
                else:
                    self.memory[self.pointer] = 0
            elif command == '[':
                if self.memory[self.pointer] == 0:
                    self.instruction_pointer = self.bracket_map[self.instruction_pointer]
            elif command == ']':
                if self.memory[self.pointer] != 0:
                    self.instruction_pointer = self.bracket_map[self.instruction_pointer]
            
            self.instruction_pointer += 1
        
        self._stream(b'', final=True)
        return self._decode_output()

    def _stream(self, data: bytes, final: bool = False):
        """Send output to output_stream, if there is one, as soon as it is whole characters.

        A character can be several bytes, so bytes are held until they complete one.
        `final` lets go of whatever is still held. Bytes that are not text are
        written as \\xNN. The stream is flushed each time, so that a program
        waiting for input has already shown what it printed.
        """
        if self.output_stream is None:
            return
        text = self._stream_decoder.decode(data, final)
        if text:
            self.output_stream.write(text)
            self.output_stream.flush()

    def _decode_output(self) -> str:
        """Decode collected output bytes to a string, with a printable-hex fallback."""
        try:
            return bytes(self.output).decode('utf-8')
        except UnicodeDecodeError:
            return ''.join(
                chr(b) if 32 <= b <= 126 else f'\\x{b:02x}' for b in self.output
            )

    def get_memory_dump(self, start: int = 0, end: Optional[int] = None) -> List[int]:
        """
        Get a dump of memory contents.
        
        Args:
            start: Start index
            end: End index (None for all used memory)
            
        Returns:
            List of memory values
        """
        if end is None:
            # Find last non-zero cell
            end = len(self.memory)
            while end > 0 and self.memory[end-1] == 0:
                end -= 1
            end = max(end, self.pointer + 1)  # Include current pointer
        
        return self.memory[start:end]
    
    def visualize_memory(self, context: int = 10) -> str:
        """
        Create a visual representation of memory around the current pointer.
        
        Args:
            context: Number of cells to show on each side of pointer
            
        Returns:
            Formatted memory visualization
        """
        start = max(0, self.pointer - context)
        end = min(self.memory_size, self.pointer + context + 1)
        
        lines = []
        
        # Memory addresses
        addr_line = "Addr: "
        for i in range(start, end):
            addr_line += f"{i:>4} "
        lines.append(addr_line)
        
        # Memory values  
        val_line = "Val:  "
        for i in range(start, end):
            val_line += f"{self.memory[i]:>4} "
        lines.append(val_line)
        
        # Pointer indicator
        ptr_line = "Ptr:  "
        for i in range(start, end):
            if i == self.pointer:
                ptr_line += "  ^^ "
            else:
                ptr_line += "     "
        lines.append(ptr_line)
        
        # ASCII representation
        char_line = "Char: "
        for i in range(start, end):
            val = self.memory[i]
            if 32 <= val <= 126:
                char_line += f"  {chr(val)} "
            else:
                char_line += "  . "
        lines.append(char_line)
        
        return '\n'.join(lines)


def main():
    """Command line interface for the brainfuck interpreter."""
    if len(sys.argv) < 2:
        print("Usage: python bf_interpreter.py <program.bf> [input] [--debug] [--interactive] [--max-steps N]")
        print("   or: python bf_interpreter.py --repl")
        sys.exit(1)
    
    if sys.argv[1] == '--repl':
        # Interactive REPL mode
        interpreter = BrainfuckInterpreter()
        print("Brainfuck REPL - Enter 'quit' to exit")
        print("Commands: .memory (show memory), .reset (reset machine)")
        
        while True:
            try:
                code = input("bf> ")
                if code.lower() in ['quit', 'exit']:
                    break
                elif code == '.memory':
                    print(interpreter.visualize_memory())
                elif code == '.reset':
                    interpreter.reset()
                    print("Machine reset")
                else:
                    result = interpreter.execute_repl(code)
                    if result:
                        print(f"Output: {repr(result)}")
            except KeyboardInterrupt:
                print("\nGoodbye!")
                break
            except Exception as e:
                print(f"Error: {e}")
    else:
        parser = argparse.ArgumentParser(
            prog='bf_interpreter.py',
            description='Run a brainfuck program.',
        )
        parser.add_argument('filename', help='path to the .bf source file')
        parser.add_argument('input', nargs='?', default='',
                            help='optional input string for the program')
        parser.add_argument('--debug', action='store_true',
                            help='print execution trace and final memory state')
        parser.add_argument('--interactive', action='store_true',
                            help='read stdin when the input buffer is exhausted')
        parser.add_argument('--max-steps', type=int, default=10_000_000, metavar='N',
                            help='abort after N steps (0 = unlimited); default 10,000,000')
        opts = parser.parse_args()

        # Auto-interactive when no input string is supplied (preserves prior behavior).
        interactive = opts.interactive or not opts.input
        # Print output as the program produces it, so that a program waiting for
        # input has already shown its side of the conversation. The debug trace
        # shows each byte itself, so there the output is printed once at the end.
        live = None if opts.debug else sys.stdout
        interpreter = BrainfuckInterpreter(interactive=interactive, output_stream=live)

        try:
            with open(opts.filename, 'r') as f:
                code = f.read()

            result = interpreter.execute(code, opts.input, debug=opts.debug,
                                         max_steps=opts.max_steps)

            if result and live is None:
                print(result, end='')

            if opts.debug:
                print(f"\nFinal memory state:")
                print(interpreter.visualize_memory())

        except FileNotFoundError:
            print(f"Error: File '{opts.filename}' not found")
            sys.exit(1)
        except BFStepLimitExceeded as e:
            # Emit whatever the program produced before the abort, then report.
            partial = interpreter._decode_output()
            if partial and live is None:
                print(partial, end='')
            sys.stdout.flush()  # keep partial output ahead of the stderr error on a merged stream
            prefix = "\n" if partial else ""
            print(f"{prefix}Error: {e} (use --max-steps 0 for unlimited)", file=sys.stderr)
            sys.exit(1)
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)


if __name__ == "__main__":
    main()