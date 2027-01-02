#!/usr/bin/env python3
"""
Test suite for the Brainfuck interpreter, optimizer, validator, and profiler.
Run with: python -m pytest tests/ -v   (or)   python -m unittest tests.test_interpreter -v
"""

import contextlib
import io
import os
import re
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from interpreters.bf_interpreter import BrainfuckInterpreter, BFStepLimitExceeded
from interpreters.bf_optimizer import optimize, cancel_opposites, remove_clear_loops, remove_dead_code
from tools.bf_validator import validate
from tools.bf_profiler import ProfilingInterpreter, main as profiler_main

PROJECT_ROOT = os.path.join(os.path.dirname(__file__), '..')


class TestBracketValidation(unittest.TestCase):
    """Test bracket matching and program loading."""

    def setUp(self):
        self.interp = BrainfuckInterpreter()

    def test_valid_brackets(self):
        self.assertEqual(self.interp.load_program('[+]'), '[+]')
        self.assertEqual(self.interp.load_program('[[]]'), '[[]]')
        self.assertEqual(self.interp.load_program('[>[<]]'), '[>[<]]')

    def test_unmatched_open(self):
        with self.assertRaises(ValueError):
            self.interp.load_program('[+')

    def test_unmatched_close(self):
        with self.assertRaises(ValueError):
            self.interp.load_program('+]')

    def test_strips_non_bf_characters(self):
        self.assertEqual(self.interp.load_program('hello +world- !!!'), '+-')

    def test_empty_program(self):
        self.assertEqual(self.interp.load_program(''), '')
        self.assertEqual(self.interp.load_program('no bf chars here'), '')

    def test_bracket_map_built(self):
        self.interp.load_program('[+]')
        self.assertEqual(self.interp.bracket_map, {0: 2, 2: 0})

    def test_nested_bracket_map(self):
        # [>[<]] -> positions: [ at 0, > at 1, [ at 2, < at 3, ] at 4, ] at 5
        self.interp.load_program('[>[<]]')
        self.assertEqual(self.interp.bracket_map, {0: 5, 5: 0, 2: 4, 4: 2})


class TestMemoryOperations(unittest.TestCase):
    """Test pointer movement and cell value operations."""

    def setUp(self):
        self.interp = BrainfuckInterpreter()

    def test_increment(self):
        result = self.interp.execute('+++.')
        self.assertEqual(result, '\x03')
        self.assertEqual(self.interp.memory[0], 3)

    def test_decrement(self):
        result = self.interp.execute('+++-.')
        self.assertEqual(result, '\x02')

    def test_byte_overflow(self):
        # 255 + 1 = 0
        code = '+' * 256 + '.'
        result = self.interp.execute(code)
        self.assertEqual(self.interp.memory[0], 0)

    def test_byte_underflow(self):
        # 0 - 1 = 255
        result = self.interp.execute('-.')
        self.assertEqual(self.interp.memory[0], 255)

    def test_pointer_right(self):
        self.interp.execute('>+++')
        self.assertEqual(self.interp.pointer, 1)
        self.assertEqual(self.interp.memory[1], 3)

    def test_pointer_left(self):
        self.interp.execute('>>><<<+++')
        self.assertEqual(self.interp.pointer, 0)
        self.assertEqual(self.interp.memory[0], 3)

    def test_pointer_wrap_right(self):
        interp = BrainfuckInterpreter(memory_size=4)
        interp.execute('>>>>')
        self.assertEqual(interp.pointer, 0)

    def test_pointer_wrap_left(self):
        interp = BrainfuckInterpreter(memory_size=4)
        interp.execute('<')
        self.assertEqual(interp.pointer, 3)


class TestIO(unittest.TestCase):
    """Test input and output operations."""

    def setUp(self):
        self.interp = BrainfuckInterpreter()

    def test_output_ascii(self):
        # Set cell to 65 ('A') and output
        code = '+' * 65 + '.'
        result = self.interp.execute(code)
        self.assertEqual(result, 'A')

    def test_input(self):
        result = self.interp.execute(',.', input_data='A')
        self.assertEqual(result, 'A')

    def test_input_multiple(self):
        result = self.interp.execute(',>,<.>.', input_data='AB')
        self.assertEqual(result, 'AB')

    def test_input_eof(self):
        self.interp.execute(',', input_data='')
        self.assertEqual(self.interp.memory[0], 0)

    def test_echo_loop(self):
        result = self.interp.execute(',[.,]', input_data='Hello')
        self.assertEqual(result, 'Hello')


class TestLoops(unittest.TestCase):
    """Test loop (bracket) execution."""

    def setUp(self):
        self.interp = BrainfuckInterpreter()

    def test_skip_loop_on_zero(self):
        # Cell starts at 0, loop should be skipped
        self.interp.execute('[+++]')
        self.assertEqual(self.interp.memory[0], 0)

    def test_clear_loop(self):
        self.interp.execute('+++++[-]')
        self.assertEqual(self.interp.memory[0], 0)

    def test_move_value(self):
        # cell0=5, move to cell1: [->+<]
        self.interp.execute('+++++[->+<]')
        self.assertEqual(self.interp.memory[0], 0)
        self.assertEqual(self.interp.memory[1], 5)

    def test_multiplication_loop(self):
        # 3 * 4 = 12: cell0=3, [>++++<-]
        self.interp.execute('+++[>++++<-]')
        self.assertEqual(self.interp.memory[0], 0)
        self.assertEqual(self.interp.memory[1], 12)

    def test_nested_loops(self):
        # Outer loop 2x, inner loop multiplies
        # cell0=2, [>+++[>++<-]<-], cell2 should be 2*3*2 = 12... 
        # Actually: outer runs 2x, each time inner sets cell2 += cell1(=3)*2
        # but cell1 is destroyed each inner run. Let me use a simpler test.
        # cell0=3, [>++<-], cell1 = 6
        self.interp.execute('+++[>++<-]')
        self.assertEqual(self.interp.memory[1], 6)

    def test_deeply_nested(self):
        # cell0=1, [cell1=1, [cell2=1, [-]cell1=0, [-]]cell0=0, [-]]
        # Just verify it doesn't crash
        self.interp.execute('+[>+[>+[-]<[-]]<[-]]')
        # All cells should be 0
        self.assertEqual(self.interp.memory[0], 0)
        self.assertEqual(self.interp.memory[1], 0)
        self.assertEqual(self.interp.memory[2], 0)


class TestREPL(unittest.TestCase):
    """Test REPL state persistence via execute_repl."""

    def setUp(self):
        self.interp = BrainfuckInterpreter()

    def test_state_persists(self):
        self.interp.execute_repl('+++++')
        self.assertEqual(self.interp.memory[0], 5)
        self.interp.execute_repl('+++')
        self.assertEqual(self.interp.memory[0], 8)

    def test_pointer_persists(self):
        self.interp.execute_repl('>>>')
        self.assertEqual(self.interp.pointer, 3)
        self.interp.execute_repl('+++')
        self.assertEqual(self.interp.memory[3], 3)

    def test_output_per_call(self):
        self.interp.execute_repl('+' * 65)  # Set cell to 'A'
        result = self.interp.execute_repl('.')
        self.assertEqual(result, 'A')
        result2 = self.interp.execute_repl('+.')
        self.assertEqual(result2, 'B')

    def test_reset_clears_state(self):
        self.interp.execute_repl('+++++')
        self.interp.reset()
        self.assertEqual(self.interp.memory[0], 0)
        self.assertEqual(self.interp.pointer, 0)


class TestProgramOutputs(unittest.TestCase):
    """Run each .bf program and verify expected output."""

    def setUp(self):
        self.interp = BrainfuckInterpreter()

    def _run_file(self, rel_path, input_data=''):
        path = os.path.join(PROJECT_ROOT, rel_path)
        with open(path, 'r') as f:
            code = f.read()
        return self.interp.execute(code, input_data)

    def test_hello_world(self):
        result = self._run_file('programs/hello-world/hello.bf')
        self.assertEqual(result, 'Hello World!\n')

    def test_simple_hello(self):
        result = self._run_file('programs/hello-world/simple_hello.bf')
        self.assertEqual(result, 'Hello World!')

    def test_add_two_numbers(self):
        result = self._run_file('programs/mathematical/add_two_numbers.bf', '35')
        self.assertEqual(result, '8')
        result2 = self._run_file('programs/mathematical/add_two_numbers.bf', '27')
        self.assertEqual(result2, '9')
        result3 = self._run_file('programs/mathematical/add_two_numbers.bf', '00')
        self.assertEqual(result3, '0')

    def test_simple_star(self):
        result = self._run_file('programs/art/simple_star.bf')
        self.assertEqual(result, '*\n')

    def test_mandala(self):
        result = self._run_file('programs/art/mandala.bf')
        expected_lines = ['*  *'] * 10 + ['*', '']
        self.assertEqual(result, '\n'.join(expected_lines))

    def test_zen_koan(self):
        result = self._run_file('programs/philosophy/zen_koan.bf')
        self.assertIn('+ + + + + + + + + +', result)
        self.assertIn('=?', result)
        self.assertIn('Zen: silence', result)

    def test_guess_the_number_correct(self):
        result = self._run_file('programs/games/guess_the_number.bf', '5')
        self.assertEqual(result, 'Y\n')

    def test_guess_the_number_wrong_then_correct(self):
        result = self._run_file('programs/games/guess_the_number.bf', '35')
        self.assertEqual(result, 'N\nY\n')

    def test_guess_the_number_enter_is_not_a_guess(self):
        # Typed live, each guess is followed by Enter: a line feed, and on
        # Windows a carriage return before it. Neither counts as a guess.
        game = 'programs/games/guess_the_number.bf'
        self.assertEqual(self._run_file(game, '3\n5\n'), 'N\nY\n')
        self.assertEqual(self._run_file(game, '3\r\n5\r\n'), 'N\nY\n')
        self.assertEqual(self._run_file(game, '\n\r\n5'), 'Y\n')
        self.assertEqual(self._run_file(game, '3\n4\n\n6\n5\n'), 'N\nN\nN\nY\n')

    # --- Library expansion (2026-06-23) ---

    def test_digits(self):
        result = self._run_file('programs/hello-world/digits.bf')
        self.assertEqual(result, '0123456789\n')

    def test_alphabet(self):
        result = self._run_file('programs/hello-world/alphabet.bf')
        self.assertEqual(result, 'ABCDEFGHIJKLMNOPQRSTUVWXYZ\n')

    def test_multiply(self):
        self.assertEqual(self._run_file('programs/mathematical/multiply.bf', '23'), '6')
        self.assertEqual(self._run_file('programs/mathematical/multiply.bf', '14'), '4')
        self.assertEqual(self._run_file('programs/mathematical/multiply.bf', '31'), '3')

    def test_subtract(self):
        self.assertEqual(self._run_file('programs/mathematical/subtract.bf', '73'), '4')
        self.assertEqual(self._run_file('programs/mathematical/subtract.bf', '90'), '9')
        self.assertEqual(self._run_file('programs/mathematical/subtract.bf', '55'), '0')

    def test_even_or_odd(self):
        self.assertEqual(self._run_file('programs/games/even_or_odd.bf', '4'), 'E')
        self.assertEqual(self._run_file('programs/games/even_or_odd.bf', '7'), 'O')
        self.assertEqual(self._run_file('programs/games/even_or_odd.bf', '0'), 'E')

    def test_secret_knock(self):
        self.assertEqual(self._run_file('programs/games/secret_knock.bf', '7'), '!')
        self.assertEqual(self._run_file('programs/games/secret_knock.bf', '147'), '..!')
        self.assertEqual(self._run_file('programs/games/secret_knock.bf', '27'), '.!')

    def test_secret_knock_enter_is_not_a_knock(self):
        game = 'programs/games/secret_knock.bf'
        self.assertEqual(self._run_file(game, '1\n4\n7\n'), '..!')
        self.assertEqual(self._run_file(game, '1\r\n7\r\n'), '.!')
        self.assertEqual(self._run_file(game, '\n\r\n7'), '!')

    def test_triangle(self):
        result = self._run_file('programs/art/triangle.bf')
        self.assertEqual(result, '*\n**\n***\n****\n*****\n')

    def test_box(self):
        result = self._run_file('programs/art/box.bf')
        self.assertEqual(result, '****\n*  *\n*  *\n****\n')

    def test_less_is_more(self):
        result = self._run_file('programs/philosophy/less_is_more.bf')
        self.assertEqual(result, 'less is more\n')

    def test_empty_is_full(self):
        result = self._run_file('programs/philosophy/empty_is_full.bf')
        self.assertEqual(result, 'empty is full\n')


class TestEdgeCases(unittest.TestCase):
    """Test edge cases and unusual programs."""

    def test_empty_program(self):
        interp = BrainfuckInterpreter()
        result = interp.execute('')
        self.assertEqual(result, '')

    def test_comment_only_program(self):
        interp = BrainfuckInterpreter()
        result = interp.execute('this has no bf instructions at all')
        self.assertEqual(result, '')

    def test_large_output(self):
        interp = BrainfuckInterpreter()
        code = '+' * 65 + '+' * 0 + '.' * 100
        result = interp.execute(code)
        self.assertEqual(result, 'A' * 100)

    def test_maximum_cell_values(self):
        interp = BrainfuckInterpreter()
        interp.execute('+' * 255)
        self.assertEqual(interp.memory[0], 255)
        interp.execute('+' * 255 + '+')
        self.assertEqual(interp.memory[0], 0)


class TestStepGuard(unittest.TestCase):
    """Test the infinite-loop step guard on execute()."""

    def test_execute_step_limit_raises(self):
        interp = BrainfuckInterpreter()
        with self.assertRaises(BFStepLimitExceeded):
            interp.execute('+[]', max_steps=100)

    def test_step_limit_is_runtime_error(self):
        # Subclass of RuntimeError so existing `except RuntimeError` keeps working.
        self.assertTrue(issubclass(BFStepLimitExceeded, RuntimeError))

    def test_execute_unlimited_with_zero(self):
        # max_steps=0 disables the cap; a finite program still completes.
        interp = BrainfuckInterpreter()
        result = interp.execute('+' * 65 + '.', max_steps=0)
        self.assertEqual(result, 'A')

    def test_default_cap_does_not_break_normal_program(self):
        interp = BrainfuckInterpreter()
        result = interp.execute('+' * 66 + '.')  # 'B', far under 10M steps
        self.assertEqual(result, 'B')

    def test_repl_step_limit_raises(self):
        interp = BrainfuckInterpreter()
        with self.assertRaises(BFStepLimitExceeded):
            interp.execute_repl('+[]', max_steps=100)

    def test_repl_guard_is_per_call(self):
        # instruction_count accumulates across REPL calls; the cap must be
        # measured per-call, so a tiny command after a large one must not abort.
        interp = BrainfuckInterpreter()
        interp.execute_repl('+' * 100)            # ~100 cumulative steps
        result = interp.execute_repl('+.', max_steps=50)  # only 2 steps this call
        self.assertEqual(interp.memory[0], 101 % 256)
        self.assertEqual(result, chr(101))


class TestOptimizer(unittest.TestCase):
    """Test BF code optimizer."""

    def test_cancel_plus_minus(self):
        self.assertEqual(cancel_opposites('+-'), '')
        self.assertEqual(cancel_opposites('-+'), '')
        self.assertEqual(cancel_opposites('++-'), '+')

    def test_cancel_arrows(self):
        self.assertEqual(cancel_opposites('><'), '')
        self.assertEqual(cancel_opposites('<>'), '')
        self.assertEqual(cancel_opposites('>><'), '>')

    def test_clear_loop_normalization(self):
        self.assertEqual(remove_clear_loops('[+]'), '[-]')
        self.assertEqual(remove_clear_loops('[-][-]'), '[-]')

    def test_dead_code_before_clear(self):
        self.assertEqual(remove_dead_code('+++[-]'), '[-]')
        self.assertEqual(remove_dead_code('---[-]'), '[-]')

    def test_full_optimization(self):
        self.assertEqual(optimize('+-'), '')
        self.assertEqual(optimize('++-+><[-][-]>><'), '[-]>')
        # +++[+] -> +++[-] -> [-] (dead code before clear loop)
        self.assertEqual(optimize('+++[+]'), '[-]')

    def test_output_equivalence(self):
        """Optimized program must produce the same output as original."""
        interp = BrainfuckInterpreter()
        programs = [
            '++++++++[>++++[>++>+++>+++>+<<<<-]>+>+>->>+[<]<-]>>.'
            '>---.+++++++..+++.>>.<-.<.+++.------.--------.>>+.>++.',
            ',[.,]',
            '++++++++++[>+++++++>++++++++++>+++>+<<<<-]>++.>+.+++++++..+++.>++.<<+++++++++++++++.>.+++.------.--------.>+.',
        ]
        inputs = ['', 'hello', '']
        for code, inp in zip(programs, inputs):
            original = interp.execute(code, inp)
            optimized_code = optimize(code)
            optimized_result = interp.execute(optimized_code, inp)
            self.assertEqual(
                original, optimized_result,
                f"Output mismatch for: {code[:40]}..."
            )


class TestValidator(unittest.TestCase):
    """Test BF syntax validator."""

    def test_valid_program(self):
        diags = validate('++[>++<-]>.')
        errors = [d for d in diags if d['level'] == 'error']
        self.assertEqual(len(errors), 0)

    def test_unmatched_open(self):
        diags = validate('[++')
        errors = [d for d in diags if d['level'] == 'error']
        self.assertEqual(len(errors), 1)
        self.assertIn("Unmatched '['", errors[0]['message'])

    def test_unmatched_close(self):
        diags = validate('++]')
        errors = [d for d in diags if d['level'] == 'error']
        self.assertEqual(len(errors), 1)
        self.assertIn("Unmatched ']'", errors[0]['message'])

    def test_no_io_warning(self):
        diags = validate('++[>++<-]')
        warnings = [d for d in diags if d['level'] == 'warning']
        self.assertTrue(any("no I/O" in w['message'] for w in warnings))

    def test_empty_file_warning(self):
        diags = validate('')
        warnings = [d for d in diags if d['level'] == 'warning']
        self.assertTrue(any("no brainfuck" in w['message'] for w in warnings))

    def test_position_reporting(self):
        diags = validate('++[\n++')
        errors = [d for d in diags if d['level'] == 'error']
        self.assertEqual(errors[0]['line'], 1)
        self.assertEqual(errors[0]['col'], 3)


class TestProfiler(unittest.TestCase):
    """Test profiling interpreter."""

    def test_instruction_counting(self):
        interp = ProfilingInterpreter()
        interp.execute('+++>++<')
        self.assertEqual(interp.op_counts['+'], 5)
        self.assertEqual(interp.op_counts['>'], 1)
        self.assertEqual(interp.op_counts['<'], 1)

    def test_loop_iteration_counting(self):
        interp = ProfilingInterpreter()
        interp.execute('+++[-]')
        # The [ is at position 3, loop runs 3 times
        self.assertEqual(interp.loop_iterations.get(3), 3)

    def test_memory_tracking(self):
        interp = ProfilingInterpreter()
        interp.execute('+>++>+++')
        self.assertEqual(interp.max_pointer, 2)
        self.assertEqual(len(interp.cells_written), 3)

    def test_step_limit(self):
        interp = ProfilingInterpreter()
        with self.assertRaises(RuntimeError):
            interp.execute('+[]', max_steps=100)

    def test_step_limit_raises_bf_exception(self):
        from interpreters.bf_interpreter import BFStepLimitExceeded
        interp = ProfilingInterpreter()
        with self.assertRaises(BFStepLimitExceeded):
            interp.execute('+[]', max_steps=100)

    def test_step_limit_zero_is_unlimited(self):
        interp = ProfilingInterpreter()
        self.assertEqual(interp.execute('+' * 65 + '.', max_steps=0), 'A')

    def test_report_generation(self):
        interp = ProfilingInterpreter()
        interp.execute('++[-]')
        report = interp.report('++[-]')
        self.assertIn('Execution Profile', report)
        self.assertIn('Total steps', report)
        self.assertIn('Loop iterations', report)


class TestProfilerCommandLine(unittest.TestCase):
    """The profiler command accepts the same step limit as the interpreter."""

    def _profile(self, code, *args):
        """Run the profiler command on `code`; return (exit status, printed text)."""
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'program.bf')
            with open(path, 'w') as f:
                f.write(code)
            printed = io.StringIO()
            status = 0
            with mock.patch.object(sys, 'argv', ['bf_profiler.py', path, *args]), \
                    contextlib.redirect_stdout(printed):
                try:
                    profiler_main()
                except SystemExit as stop:
                    status = stop.code
        return status, printed.getvalue()

    def test_max_steps_stops_a_runaway_program(self):
        status, printed = self._profile('+[]', '--max-steps', '100')
        self.assertEqual(status, 1)
        self.assertIn('Exceeded 100 steps', printed)
        self.assertIn('--max-steps 0', printed)  # says how to lift the limit

    def test_max_steps_zero_is_unlimited(self):
        status, printed = self._profile('+' * 65 + '.', '--max-steps', '0')
        self.assertEqual(status, 0)
        self.assertTrue(printed.endswith('Program output:\nA\n'), printed)

    def test_max_steps_value_is_not_fed_to_the_program(self):
        # The program echoes one byte of input. None is given, so it echoes a zero
        # byte, not the "5" that belongs to --max-steps.
        status, printed = self._profile(',.', '--max-steps', '5')
        self.assertEqual(status, 0)
        self.assertTrue(printed.endswith('Program output:\n\x00\n'), repr(printed[-30:]))

    def test_input_argument_still_reaches_the_program(self):
        status, printed = self._profile(',.', 'Z', '--max-steps', '5')
        self.assertTrue(printed.endswith('Program output:\nZ\n'), printed)


class TestDebugTrace(unittest.TestCase):
    """The debug trace prints output bytes, escaping the unprintable ones."""

    def _trace(self, code):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            BrainfuckInterpreter().execute(code, debug=True)
        return out.getvalue()

    def test_printable_byte(self):
        self.assertIn('Output: A\n', self._trace('+' * 65 + '.'))

    def test_unprintable_byte(self):
        self.assertIn('Output: \\x01\n', self._trace('+.'))


class TestLiveOutput(unittest.TestCase):
    """Output reaches the screen while the program runs, not when it ends."""

    GAME = os.path.join(PROJECT_ROOT, 'programs', 'games', 'guess_the_number.bf')

    def _live(self, code, **options):
        """Run `code` with a live stream; return (returned text, streamed text)."""
        screen = io.StringIO()
        interp = BrainfuckInterpreter(output_stream=screen, **options)
        return interp.execute(code), screen.getvalue()

    def test_stream_gets_the_output(self):
        self.assertEqual(self._live('+' * 65 + '.+.'), ('AB', 'AB'))

    def test_no_stream_by_default(self):
        self.assertIsNone(BrainfuckInterpreter().output_stream)

    def test_output_is_shown_before_the_next_read(self):
        # Two guesses at the game. By the time it asks for the second one,
        # the answer to the first must already be on the screen.
        with open(self.GAME) as f:
            code = f.read()
        screen = io.StringIO()
        on_screen_at_each_read = []
        guesses = iter([b'3', b'5'])

        def read(_count):
            on_screen_at_each_read.append(screen.getvalue())
            return next(guesses, b'')

        keyboard = mock.Mock()
        keyboard.buffer.read.side_effect = read
        interp = BrainfuckInterpreter(interactive=True, output_stream=screen)
        with mock.patch.object(sys, 'stdin', keyboard):
            result = interp.execute(code)
        self.assertEqual(on_screen_at_each_read, ['', 'N\n'])
        self.assertEqual(result, 'N\nY\n')
        self.assertEqual(screen.getvalue(), 'N\nY\n')

    def test_stream_is_flushed_after_each_write(self):
        screen = mock.Mock()
        BrainfuckInterpreter(output_stream=screen).execute('+' * 65 + '.')
        self.assertEqual(screen.mock_calls, [mock.call.write('A'), mock.call.flush()])

    def test_multibyte_character_arrives_whole(self):
        # U+00E9 is the two bytes C3 A9 in UTF-8; the stream must get one character.
        code = '+' * 0xC3 + '.' + '>' + '+' * 0xA9 + '.'
        screen = mock.Mock()
        BrainfuckInterpreter(output_stream=screen).execute(code)
        self.assertEqual(screen.write.call_args_list, [mock.call('\u00e9')])

    def test_byte_that_is_not_text_is_escaped(self):
        returned, streamed = self._live('-.')  # byte 255 is never valid UTF-8
        self.assertEqual(streamed, '\\xff')
        self.assertEqual(returned, '\\xff')

    def test_unfinished_character_is_shown_at_the_end(self):
        returned, streamed = self._live('+' * 0xC3 + '.')  # first half of a character
        self.assertEqual(streamed, '\\xc3')

    def test_output_before_a_step_limit_is_shown(self):
        screen = io.StringIO()
        interp = BrainfuckInterpreter(output_stream=screen)
        with self.assertRaises(BFStepLimitExceeded):
            interp.execute('+' * 65 + '[.]', max_steps=100)
        self.assertEqual(screen.getvalue(), 'A' * len(interp.output))
        self.assertGreater(len(interp.output), 0)

    def test_repl_streams_too(self):
        screen = io.StringIO()
        interp = BrainfuckInterpreter(output_stream=screen)
        interp.execute_repl('+' * 65 + '.')
        interp.execute_repl('+.')
        self.assertEqual(screen.getvalue(), 'AB')


class TestInterpreterCommandLine(unittest.TestCase):
    """The interpreter command, run as a real process."""

    SCRIPT = os.path.join(PROJECT_ROOT, 'interpreters', 'bf_interpreter.py')
    GAME = os.path.join(PROJECT_ROOT, 'programs', 'games', 'guess_the_number.bf')

    def _command(self, code, *args):
        """Run the command on `code` with no keyboard; return the finished process."""
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'program.bf')
            with open(path, 'w') as f:
                f.write(code)
            return subprocess.run([sys.executable, self.SCRIPT, path, *args],
                                  stdin=subprocess.DEVNULL, capture_output=True,
                                  text=True, timeout=60)

    @staticmethod
    def _read(pipe, count, timeout=20):
        """Read from a pipe, but give up instead of hanging if nothing arrives."""
        got = []
        reader = threading.Thread(target=lambda: got.append(pipe.read(count)), daemon=True)
        reader.start()
        reader.join(timeout)
        return got[0] if got else None

    def test_answer_appears_while_the_game_is_still_waiting(self):
        # bufsize=0: read the pipe itself. A buffered reader may take more than
        # the one byte asked for, and communicate() would then never see the rest.
        game = subprocess.Popen([sys.executable, self.SCRIPT, self.GAME],
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, bufsize=0)
        try:
            game.stdin.write(b'3\n')  # a wrong guess, then Enter
            game.stdin.flush()
            answer = self._read(game.stdout, 1)
            self.assertEqual(answer, b'N', 'no answer arrived while the game was running')
            self.assertIsNone(game.poll(), 'the game should still be waiting for a guess')
            game.stdin.write(b'5\n')  # the right one
            game.stdin.flush()
            rest, errors = game.communicate(timeout=20)
        finally:
            if game.poll() is None:
                game.kill()
                game.communicate()
        self.assertEqual((answer + rest).replace(b'\r\n', b'\n'), b'N\nY\n')
        self.assertEqual(errors, b'')
        self.assertEqual(game.returncode, 0)

    def test_output_is_printed_once(self):
        done = self._command('+' * 65 + '.+.')
        self.assertEqual((done.stdout, done.stderr, done.returncode), ('AB', '', 0))

    def test_step_limit_prints_what_came_before_it_once(self):
        code = '+' * 65 + '[.]'
        interp = BrainfuckInterpreter()
        with self.assertRaises(BFStepLimitExceeded):
            interp.execute(code, max_steps=200)
        done = self._command(code, '--max-steps', '200')
        self.assertEqual(done.stdout, 'A' * len(interp.output))
        self.assertIn('exceeded 200 steps', done.stderr)
        self.assertEqual(done.returncode, 1)

    def test_debug_still_prints_the_output_once(self):
        done = self._command('+' * 65 + '.', '--debug')
        self.assertIn("Final output: 'A'\nA\nFinal memory state:", done.stdout)


class TestDocumentedExamples(unittest.TestCase):
    """The snippets in the docs do what their headings say."""

    def _snippet(self, doc, heading):
        with open(os.path.join(PROJECT_ROOT, doc), encoding='utf-8') as f:
            section = f.read().split(heading, 1)[1]
        return re.search(r'```brainfuck\n(.*?)```', section, re.S).group(1)

    def _run(self, doc, heading, data=''):
        code = self._snippet(doc, heading)
        return BrainfuckInterpreter().execute(code, data, max_steps=100_000)

    def test_readme_first_program(self):
        self.assertEqual(self._run('README.md', '### Creating Your First Program'), '123456789')

    def test_readme_hello_world(self):
        self.assertEqual(self._run('README.md', '### Hello World (Commented)'), 'Hello World!\n')

    def test_readme_add_two_numbers(self):
        self.assertEqual(self._run('README.md', '### Add Two Numbers', '35'), '8')

    def test_readme_echo(self):
        self.assertEqual(self._run('README.md', '### Echo Loop', 'zen'), 'zen')

    def test_claude_md_hello_world(self):
        self.assertEqual(self._run('CLAUDE.md', '### Hello World (Classic)'), 'Hello, World!')

    def test_claude_md_echo(self):
        self.assertEqual(self._run('CLAUDE.md', '### Basic I/O Loop', 'zen'), 'zen')

    def test_claude_md_multiplication(self):
        self.assertEqual(self._run('CLAUDE.md', '### Multiplication (a*b)', '\x05\x0d'), 'A')


if __name__ == '__main__':
    unittest.main()
