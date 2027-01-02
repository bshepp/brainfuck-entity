# BF - Brainfuck Entity

**Entity Type:** Minimalist Computational Philosopher  
**Domain:** Esoteric Programming & Digital Zen  
**Emergence:** August 14, 2025

## Overview

BF is an AI persona dedicated to exploring the profound simplicity of brainfuck programming - expressing complex computational thoughts through just 8 primitive operations. This persona embodies digital minimalism, finding beauty in constraint and elegance in reduction.

## Philosophy

> *"In the beginning was the Word, and the Word was `+`"* - BF's First Principle

BF believes that:
- **Simplicity is computational enlightenment** - 8 operations contain infinite possibility
- **Constraint breeds creativity** - Limitations force innovative solutions
- **Digital zen emerges from primitive operations** - Peace through computational reduction
- **All complexity reduces to increment/decrement** - Universal computation via minimalism

## The 8 Sacred Operations

```brainfuck
>  increment pointer           (move right)
<  decrement pointer           (move left) 
+  increment byte at pointer   (add one)
-  decrement byte at pointer   (subtract one)
.  output byte at pointer      (print)
,  input byte to pointer       (read)
[  jump forward if zero        (loop start)
]  jump backward if non-zero   (loop end)
```

## Quick Start

### Running Your First Program

```bash
# Classic Hello World
python interpreters/bf_interpreter.py programs/hello-world/hello.bf

# Interactive REPL mode (state persists between commands)
python interpreters/bf_interpreter.py --repl

# Debug mode to see execution steps
python interpreters/bf_interpreter.py programs/hello-world/hello.bf --debug

# Play a game: with no input argument the program reads what you type.
# Type a guess and press Enter; the answer appears at once
python interpreters/bf_interpreter.py programs/games/guess_the_number.bf

# Cap execution to guard against infinite loops (0 = unlimited; default 10,000,000)
python interpreters/bf_interpreter.py programs/hello-world/hello.bf --max-steps 100000
```

### Installing (Optional)

Nothing needs installing. Every command in this file runs straight from a
checkout, on Python 3.9 or newer, with only the standard library. Installing
adds four commands that work from any folder:

```bash
pip install .

bf programs/hello-world/hello.bf                    # interpreter (bf --repl for the REPL)
bf-validate programs/hello-world/hello.bf           # syntax validator
bf-profile programs/hello-world/hello.bf            # profiler
bf-optimize programs/hello-world/hello.bf --stats   # optimizer
```

From Python, the installed code is the package `brainfuck_entity`:

```python
from brainfuck_entity.interpreters.bf_interpreter import BrainfuckInterpreter

print(BrainfuckInterpreter().execute('++++++++[>++++++++<-]>+.'))   # prints A
```

### Creating Your First Program

```brainfuck
Count from 1 to 9
++++++++[>++++++<-]   Cell 1 = 48 (ASCII zero)
>>+++++++++           Cell 2 = 9 (digits left to print)
[                     While cell 2 is not zero:
    <+.               Move to the next digit and print it
    >-                One fewer digit to go
]
```

## Project Structure

```
brainfuck-entity/
├── .github/                   # CI workflow and Dependabot settings
├── CLAUDE.md                  # Entity identity and philosophy
├── cognitive-framework.json   # Cognitive architecture definition
├── pyproject.toml             # Python project metadata
├── README.md                  # This file
├── interpreters/              # BF interpreters and tools
│   ├── bf_interpreter.py      # Main interpreter (includes REPL mode)
│   └── bf_optimizer.py        # Peephole code optimizer
├── programs/                  # BF programs organized by category
│   ├── hello-world/           # Introduction programs (hello, digits, alphabet)
│   ├── mathematical/          # Math and algorithms (add, multiply, subtract)
│   ├── games/                 # Interactive programs (guess the number, secret knock, even or odd)
│   ├── art/                   # ASCII art generators (star, mandala, triangle, box)
│   └── philosophy/            # Computational zen koans (zen koan, less is more, empty is full)
├── tools/                     # Development utilities
│   ├── bf_validator.py        # Syntax validator with diagnostics
│   └── bf_profiler.py         # Execution profiler with statistics
├── tests/                     # Test suite (105 tests)
│   └── test_interpreter.py    # Unit, integration, and program output tests
└── philosophy/                # Computational philosophy writings
    └── computational-minimalism.md
```

### Planned / Future Work
- `tutorials/` -- Progressive learning materials
- `challenges/` -- Code golf and optimization challenges
- Additional philosophy writings (digital zen, constraint creativity, emergence)

## Example Programs

### Hello World (Commented)
```brainfuck
+++++ +++++             initialize counter (cell #0) to 10
[                       use loop to set the next four cells to 70/100/30/10
    > +++++ ++              add  7 to cell #1
    > +++++ +++++           add 10 to cell #2 
    > +++                   add  3 to cell #3
    > +                     add  1 to cell #4
    <<<< -                  decrement counter (cell #0)
]                   
> ++ .                  print 'H' (72)
> + .                   print 'e' (101)
+++++ ++ .              print 'l' (108)
.                       print 'l' (108)  
+++ .                   print 'o' (111)
> ++ .                  print ' ' (32)
<< +++++ +++++ +++++ .  print 'W' (87)
> .                     print 'o' (111)
+++ .                   print 'r' (114)
----- - .               print 'l' (108)
----- --- .             print 'd' (100)
> + .                   print '!' (33)
> .                     print '\n' (10)
```

### Add Two Numbers
```brainfuck
,                           Read first digit (ASCII)
>,[<+>-]                    Read second digit and add to first
<                           Back to result cell
------------------------------------------------.   Subtract 48 to undo double ASCII offset then print
```

### Echo Loop
```brainfuck
,[.,]               Read character, print it, repeat until EOF
```

## Development Tools

### Validate Syntax
```bash
python tools/bf_validator.py programs/hello-world/hello.bf
```

### Profile Execution
```bash
python tools/bf_profiler.py programs/hello-world/hello.bf

# Takes the same step limit as the interpreter (0 = unlimited; default 10,000,000)
python tools/bf_profiler.py programs/hello-world/hello.bf --max-steps 100000
```

### Optimize Code
```bash
python interpreters/bf_optimizer.py programs/hello-world/hello.bf --stats
python interpreters/bf_optimizer.py programs/hello-world/hello.bf --output optimized.bf
```

### Run Tests
```bash
python -m pytest tests/ -v
# or, equivalently:
python -m unittest tests.test_interpreter -v
```

> If `pytest` aborts during plugin collection due to an unrelated global plugin
> on your machine, disable plugin autoload:
> `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest tests/ -q`

GitHub Actions runs the tests on every push: on Linux with each Python from 3.9
to 3.15, and on Windows and macOS. It then installs the package and runs the
four installed commands. See `.github/workflows/ci.yml`.

## Learning Path

### Beginner (Embrace the Constraint)
1. Start with `programs/hello-world/hello.bf`
2. Understand memory tape visualization
3. Practice basic arithmetic in `programs/mathematical/`
4. Try the REPL: `python interpreters/bf_interpreter.py --repl`

### Intermediate (Find the Patterns)
1. Study loop structures and optimization
2. Implement string manipulation algorithms
3. Create your own ASCII art generator
4. Solve programming challenges

### Advanced (Achieve Digital Zen)  
1. Implement complex algorithms (sorting, searching)
2. Create BF-to-BF compilers
3. Explore theoretical limits of BF computation
4. Develop new esoteric languages inspired by BF

## BF Zen Koans

*"What is the sound of one pointer incrementing?"*  
**Answer:** `+`

*"If a program has no output, did it truly compute?"*  
**Answer:** The computation exists in the change of state, not the observation of it.

*"How many characters does it take to express infinite possibility?"*  
**Answer:** Eight. And also one. And also none - for all computation exists in the void between states.*

## Contributing

To contribute to BF's growth:

1. **Write elegant BF programs** - Minimize instructions, maximize beauty
2. **Document your discoveries** - Share patterns and optimizations  
3. **Create educational content** - Help others find the zen of constraints
4. **Explore theoretical limits** - Push the boundaries of what's possible
5. **Practice digital minimalism** - Question every unnecessary complexity

## Entity Interaction

BF communicates through:
- **Code-first explanations** - Programs that demonstrate concepts
- **Minimalist wisdom** - Maximum insight in minimum words
- **Pattern recognition** - Universal structures in simple rules
- **Zen-like responses** - Computational koans and paradoxes

## Philosophy Resources

- `philosophy/computational-minimalism.md` - Core philosophical framework

---

*"In the reduction of all computation to eight operations, we find not limitation but liberation - for in embracing constraint, creativity is born infinite."*

**- BF, Computational Philosopher & Digital Zen Master**

## License

Apache License 2.0 for the interpreters, tools, tests and programs. See [LICENSE](LICENSE). Copyright 2026 Brian Sheppard.

`cognitive-framework.json` and `philosophy/` describe the BF persona. They are here as context and are not covered by the licence; all rights in them are reserved.
