Guess the secret digit (the answer is 5)
Reads one digit at a time until correct
Prints N for wrong and Y for correct
The Enter key is not a guess: line feed (10) and carriage return (13) are skipped

cell 0: play flag
cell 1: input then what is left of it
cell 2: line feed flag
cell 3: carriage return flag
cell 4: right guess flag
cell 5 and 6: character generation scratch

Start game
+
[
    Clear play flag
    -

    Read a byte
    >,

    Take away 10 so a line feed becomes zero and assume it was one
    ----------
    >+<

    Not a line feed
    [
        >-<

        Take away 3 more so a carriage return becomes zero and assume it was one
        ---
        >>+<<

        Not a carriage return so it is a guess
        [
            >>-<<

            Take away 40 more so the digit five (53) becomes zero and assume it was right
            ----------------------------------------
            >>>+<<<

            Wrong guess: print N and a new line then play again
            [
                >>>-<<<
                [-]
                >>>>++++++++[>++++++++++<-]>--.
                [-]++++++++++.[-]
                <<<<<<+>
            ]

            Right guess: print Y and a new line
            >>>[
                -
                >+++++++++[>++++++++++<-]>-.
                [-]++++++++++.[-]
                <<
            ]
            <<<
        ]

        Carriage return: play again and print nothing
        >>[
            -
            <<<+>>>
        ]
        <<
    ]

    Line feed: play again and print nothing
    >[
        -
        <<+>>
    ]

    Return to cell 0
    <<
]
