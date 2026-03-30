# Overview

This is an interactive Tkinter-based Python application for doing polyform packing puzzles. Cartesian, hexagonal, triangular, and polyabolo grids are supported, as well as grids based on trihexagonal (kagome) and Pythagorean tilings. A simple DFS solver is also implemented for automated searching.

# Controls

The main application window shows the pool of remaining pieces on the left and the board on the right. 

- To select a piece in the pool, click on it, or press `space` to cycle through the remaining pieces.
- To place the selected piece, click in the board. It will be put in the currently highlighted position.
- To select a piece on the board, click on it.
- To deselect the selected piece, right click or press `q`.
- To rotate the selected piece, use the scroll wheel or press `a` and `d`.
- To flip the selected piece, middle click or press `s`.
- Shift-clicking on one or more spaces on the board will highlight the remaining pieces in the pool that can cover them. To reset this, shift-click on the spaces again or shift-right click to deselect them all.

Other functions are accessed via the menu bar. Graphical board/piece editing and session saving/loading are not fully implemented yet.

## Solver

The solver can be accessed with `Solve > Start solving` in the menu bar. This is a general solver using a depth-first search (DFS) algorithm that works for any cell type and with any set of pieces on any board. It is guaranteed to find a solution if one exists, though it may be very slow. The algorithm prefers to search cells around the edge of the board and adjacent to already-placed pieces, and searches cells that admit the fewest number of piece orientations first.

The solver will not remove any pieces that were placed before it started, these will be taken as initial conditions. It will leave the board in a solved state if it finds a solution; if there is no solution it will leave the board as it found it.

# Command line arguments

The board and pieces can be set using the command line arguments `-b` (or `--board`) and `-p` (or `--pieces`) respectively.

The `-p` argument specifies the file to load the pieces from. Examples can be found in the `pieces` directory.

The `-b` argument specifies the board shape and size. This is done by first specifying the cell type, then the board shape, then the dimensions. For example, `-b Cartesian Rectangle 10 6`.

The board and pieces must have the same cell type.

## Available cell types and board shapes

- `Cartesian` (Square grid)
  - `Rectangle`
    - Parameters: width, height
- `Hexagonal` (Hexagonal grid)
  - `Parallelogram`
    - Parameters: width, height
  - `Triangle`
    - Parameters: width
- `Triangular` (Triangular grid)
  - `Rectangle`
    - Parameters: width, height
  - `Parallelogram`
    - Parameters: width, height
  - `Triangle`
    - Parameters: width
- `Bolo` (Grid of quarter squares for polyaboloes)
  - `Rectangle`
    - Parameters: width, height
- `Kagome` (Grid of hexagons and triangles based on trihexagonal (kagome) tiling)
  - `Rectangle`
    - Parameters: width, height
- `Pythagorean` (Grid of differently sized squares based on Pythagorean tiling)
  - `Rectangle`
    - Parameters: width, height

## Examples

- `python main.py -p pieces/Cartesian/pentominoes.txt -b Cartesian Rectangle 10 6` 
  - Pentominoes in a 10 x 6 rectangle (default)
- `python main.py -p pieces/Cartesian/hexominoes.txt -b Cartesian Rectangle 15 15`
  - Hexominoes in a 15 x 15 square (15 holes will remain)
- `python main.py -p pieces/Cartesian/heptominoes.txt -b Cartesian Rectangle 33 23`
  - Heptominoes in a 33 x 23 rectangle (3 holes will remain)
- `python main.py -p pieces/Triangular/hexiamonds.txt -b Triangular Parallelogram 18 4`
  - Hexiamonds in an 9 x 4 parallelogram
- `python main.py -p pieces/Triangular/hexiamonds.txt -b Triangular Parallelogram 12 6`
  - Hexiamonds in an 6 x 6 parallelogram
- `python main.py -p pieces/Hexagonal/hexahexes.txt -b Hexagonal Triangle 31`
  - Hexahexes in an 31 cell wide triangle (4 holes will remain)
- `python main.py -p pieces/Bolo/pentaboloes.txt -b Bolo Rectangle 15 5`
  - Pentaboloes in a 15 x 5 rectangle