import random
from math import inf
from itertools import chain
import tkinter as tk
from tkinter import ttk
from tkinter import filedialog
import os
from argparse import ArgumentParser
from colorsys import hsv_to_rgb

from cells import *
from pieces import *

def from_rgb(rgb):
    '''
        Translates an rgb tuple to a tkinter friendly color code.
    '''
    r, g, b = rgb
    return f'#{r:02x}{g:02x}{b:02x}'

def from_hsv(hsv):
    '''
        Translates an hsv tuple to a tkinter friendly color code.
    '''
    r, g, b = hsv_to_rgb(*hsv)
    return from_rgb((int(r * 255), int(g * 255), int(b * 255)))

def flattenCoords(coordList):
    '''
        Flatten a list of points `[(x1, y1), (x2, y2), ...]` into a list of coordinates `[x1, y1, x2, y2, ...]`.
    '''
    out = []
    for x, y in coordList:
        out.append(x)
        out.append(y)
    return out

class Board(object):
    def __init__(self):
        # spaces is a mapping from the board's cells to the piece occupying the cell, or None if the cell is empty
        self.spaces = {}
        self.holes = set()
        self.originParity = 0
        self.cellType = CartesianCell

    @classmethod
    def newFromSpaces(cls, spaces, cellType, originParity=0):
        out = Board()
        out.spaces = {s: None for s in spaces}
        out.originParity = originParity
        out.cellType = cellType
        return out
    
    def emptyCopy(self):
        out = Board()
        out.spaces = {s: None for s in self.spaces.keys()}
        out.originParity = self.originParity
        out.cellType = self.cellType
        return out

    def getParity(self, cell):
        return cell.getParity(self.originParity)
    
    def allCenters(self):
        '''
            Iterator over all possible locations for piece centers, including board cells and holes 
        '''
        return chain(self.spaces.keys(), self.holes)
    
    def occupied(self, cell):
        '''
            Returns True if `cell` is present on the board and is occupied by a piece, False otherwise
        '''
        try:
            return self.spaces[cell] is not None
        except KeyError:
            return False
        
    def removeCell(self, cell, hole=True):
        try:
            del self.spaces[cell]
            if hole:
                self.holes.add(cell)
            return True
        except KeyError:
            return False
        
    def addCell(self, cell):
        if cell not in self.spaces:
            self.spaces[cell] = None
        try:
            self.holes.remove(cell)
        except KeyError:
            pass

    def toggleCell(self, cell, hole=True):
        if not self.removeCell(cell, hole):
            self.addCell(cell)

    @classmethod
    def rectangularBoard(cls, width, height):
        '''
            Returns an empty rectangular board of Cartesian cells with the given width and height.
        '''
        return cls.newFromSpaces((CartesianCell(x, y) for y in range(height) for x in range(width)), CartesianCell)
    
    @classmethod
    def hexParallelogramBoard(cls, width, height):
        '''
            Returns an empty parallelogram-shaped board of hexagonal cells
        '''
        return cls.newFromSpaces((HexagonalCell(x, y) for y in range(height) for x in range(width)), HexagonalCell)
    
    @classmethod
    def hexTriangleBoard(cls, width):
        return cls.newFromSpaces((HexagonalCell(x, y) for y in range(width) for x in range(width - y)), HexagonalCell)
    
    @classmethod
    def triRectBoard(cls, width, height):
        return cls.newFromSpaces((TriangularCell(x, y) for y in range(height) for x in range(width)), TriangularCell)
    
    @classmethod
    def triParallelogramBoard(cls, width, height):
        return cls.newFromSpaces((TriangularCell(x, y) for y in range(height) for x in range(y, width + y)), TriangularCell)
    
    @classmethod
    def triTriangleBoard(cls, width):
        return cls.newFromSpaces((TriangularCell(x, y) for y in range(width) for x in range(y, width - y)), TriangularCell)
    
    @classmethod
    def boloRectangleBoard(cls, width, height):
        return cls.newFromSpaces((QuarterSquareCell(x, y) for y in range(4 * height) for x in range(width)), QuarterSquareCell)
    
    @classmethod
    def kagomeBoard(cls, width, height):
        return cls.newFromSpaces((KagomeCell(x, y) for y in range(height) for x in range(width)), KagomeCell)
    
    @classmethod
    def pythagoreanBoard(cls, width, height):
        return cls.newFromSpaces((PythagoreanCell(x, y) for y in range(height) for x in range(width)), PythagoreanCell)

def divCeil(a, b):
    '''
        Returns a / b rounded up to the nearest integer
    '''
    if a % b == 0:
        return a // b
    else:
        return a // b + 1

def bestRows(n, width, height):
    '''
        Returns a tuple `(rows, columns)` to divide a box of the given 
        dimensions into so that there are at least `n` approximately
        square pieces
    '''
    out = (1, n)
    bestRatio = inf
    for rows in range(1, n + 1):
        columns = divCeil(n, rows)
        w, h = width / columns, height / rows
        aspectRatio = max(w, h) / min(w, h)
        if aspectRatio < bestRatio:
            out = (rows, columns)
            bestRatio = aspectRatio
    return out

class TkBoardAndPieces(object):
    def __init__(self, board, pieces, pieceCounts, boardCanvas, pieceCanvas, canvasDimensions=None):
        self.board = board
        self.pieces = pieces
        if pieceCounts is None:
            self.pieceCounts = [1 for _ in pieces]
        else:
            self.pieceCounts = [max(c, 1) for c in pieceCounts]
        self.boardCanvas = boardCanvas
        self.pieceCanvas = pieceCanvas

        self.selected = None
        self.selectedTkShapes = []

        self.boardTkShapes = {}
        self.piecePreviewTkShapes = []
        self.piecePreviewTkText = []
        self.updateCanvases(canvasDimensions)

        self.targetPos = (self.boardCanvasWidth // 2, self.boardCanvasHeight // 2)

    def updateCanvases(self, canvasDimensions=None):
        # update canvas parameters
        if canvasDimensions:
            self.boardCanvasWidth, self.boardCanvasHeight, self.pieceCanvasWidth, self.pieceCanvasHeight = canvasDimensions
        else:
            self.boardCanvasWidth = self.boardCanvas.winfo_width()
            self.boardCanvasHeight = self.boardCanvas.winfo_height()
            self.pieceCanvasWidth = self.pieceCanvas.winfo_width()
            self.pieceCanvasHeight = self.pieceCanvas.winfo_height()

        # recreate board and piece previews
        self.redrawBoard()
        self.resetPiecePreviews()
        if self.selected is not None:
            self.resetSelectedPosition()

    def redrawBoard(self):
        # delete existing board shapes
        for shapeId in self.boardTkShapes.values():
            self.boardCanvas.delete(shapeId)

        # determine cell scale
        wholeBoard = Piece(list(self.board.spaces.keys()))
        minX = wholeBoard.baseMinX
        maxX = wholeBoard.baseMaxX
        minY = wholeBoard.baseMinY
        maxY = wholeBoard.baseMaxY
        self.boardCellScale = min(self.boardCanvasWidth // (maxX - minX), self.boardCanvasHeight // (maxY - minY))
        self.boardX0 = (self.boardCanvasWidth / 2) - (self.boardCellScale * (maxX + minX) / 2)
        self.boardY0 = (self.boardCanvasHeight / 2) - (self.boardCellScale * (maxY + minY) / 2)

        # create new board shapes
        self.boardTkShapes = {
            pos: self.boardCanvas.create_polygon(
                *pos.polyPoints(self.boardX0, self.boardY0, self.boardCellScale, self.board.originParity), 
                fill="white", 
                outline="black", 
                tags="board"
            ) for pos in self.board.spaces
        }
        self.boardCanvas.tag_lower("board")

    def reset(self, board, pieces, pieceCounts):
        self.deleteShapes()
        self.__init__(board, pieces, pieceCounts, self.boardCanvas, self.pieceCanvas)

    def piecePreviewColor(self, i):
        '''
            Returns the color to use for the piece at index `i` in the piece 
            preview canvas.
        '''
        return 'red' if i == self.selected else 'yellow'
    
    def resetPiecePreviews(self):
        '''
            (Re-)create the piece previews shown on the piece canvas. 
        '''
        # delete existing shapes
        for pieceShapes in self.piecePreviewTkShapes:
            for shapeId in pieceShapes:
                self.pieceCanvas.delete(shapeId)
        for textId in self.piecePreviewTkText:
            self.pieceCanvas.delete(textId)
        self.piecePreviewTkShapes = []

        if self.pieces:
            # pick number of rows based on which choice makes the boxes most nearly square
            rows, columns = bestRows(len(self.pieces), self.pieceCanvasWidth, self.pieceCanvasHeight)
            # split piece canvas into `rows` rows and `columns` columns
            rowHeight = self.pieceCanvasHeight / rows
            columnWidth = self.pieceCanvasWidth / columns
            self.previewRows = rows
            self.previewColumns = columns
            self.previewRowHeight = rowHeight
            self.previewColumnWidth = columnWidth

            # piece scale is set to the largest scale at which all pieces will fit in their boxes
            # the center of each piece is placed in the center of its box
            scale = min(
                min(
                    columnWidth / max(-piece.baseMinX, 0.01), 
                    columnWidth / max(piece.baseMaxX, 0.01), 
                    rowHeight / max(-piece.baseMinY, 0.01), 
                    rowHeight / max(piece.baseMaxY, 0.01)
                ) / 2 * 0.9 for piece in self.pieces
            )

            for i, (piece, count) in enumerate(zip(self.pieces, self.pieceCounts)):
                row, column = divmod(i, columns)
                color = self.piecePreviewColor(i)

                self.piecePreviewTkShapes.append([
                    self.pieceCanvas.create_polygon(
                        *cell.polyPoints((column + 0.5) * columnWidth, (row + 0.5) * rowHeight, scale, piece.centerParity),
                        fill=color
                    ) for cell in piece.cells
                ])

                if count > 1:
                    self.piecePreviewTkText.append(self.pieceCanvas.create_text(
                        (column + 0.5) * columnWidth, 
                        (row + 0.5) * rowHeight, 
                        text='x' + str(count)
                    ))
                
    def closestCells(self, x, y, parity=None):
        '''
            Returns a list of the cells on the board ordered by distance from 
            their center to the given canvas coordinates (`x`, `y`).
            If `parity` is given, the list will contain only cells of the 
            given parity.
        '''
        if parity is None:
            return sorted(self.board.allCenters(), 
                          key=lambda cell : distanceSquared(cell.centerPoint(self.boardX0, self.boardY0, self.boardCellScale, self.board.originParity), (x, y)))
        else:
            return sorted((cell for cell in self.board.allCenters() if cell.getParity(self.board.originParity) == parity), 
                          key=lambda cell : distanceSquared(cell.centerPoint(self.boardX0, self.boardY0, self.boardCellScale, self.board.originParity), (x, y)))
        
    def closestFit(self, piece, x, y):
        '''
            Returns the closest position on the board to the given canvas 
            coordinates (`x`, `y`) where the given piece will fit,
            or `None` if the piece can't fit anywhere.
        '''
        for cell in self.closestCells(x, y, parity=piece.centerParity):
            if piece.fits(self.board, cell):
                return cell
        return None
        
    def moveTargetPos(self, x, y):
        '''
            Set the target position for the selected piece. This is called 
            when the mouse moves.
        '''
        self.targetPos = (x, y)
        if self.selected is not None:
            self.resetSelectedPosition()

    def resetSelectedPosition(self, cell=None):
        '''
            Move the selected piece to the position closest to the target 
            position where it will fit. Returns a tuple of two values. The 
            first value is a boolean indicating whether the piece will fit 
            anywhere, the second value is the position where the piece will 
            be shown on the board.
        '''
        targetX, targetY = self.targetPos
        selectedPiece = self.pieces[self.selected]
        cell = cell if cell is not None else self.closestFit(selectedPiece, targetX, targetY)
        if cell:
            for pos, shapeId in zip(selectedPiece.cells, self.selectedTkShapes):
                self.boardCanvas.coords(
                    shapeId, 
                    *flattenCoords((cell + pos).polyPoints(self.boardX0, self.boardY0, self.boardCellScale, self.board.originParity))
                )
                self.boardCanvas.itemconfig(shapeId, fill='yellow', outline='white', width=1)
            return True, cell
        else:
            # piece can't fit anywhere in current orientation
            showAt = self.closestCells(targetX, targetY, parity=selectedPiece.centerParity)[0]
            for pos, shapeId in zip(selectedPiece.cells, self.selectedTkShapes):
                self.boardCanvas.coords(
                    shapeId, 
                    *flattenCoords((showAt + pos).polyPoints(self.boardX0, self.boardY0, self.boardCellScale, self.board.originParity))
                )
                self.boardCanvas.itemconfig(shapeId, fill='', outline='black', width=10)
            return False, showAt
        
    def rotateSelectedCCW(self):
        '''
            Rotate the selected piece counterclockwise and move it to the 
            position closest to the target position where it will fit.
        '''
        if self.selected is not None:
            self.pieces[self.selected].rotateCCW()
            self.resetSelectedPosition()

    def rotateSelectedCW(self):
        '''
            Rotate the selected piece clockwise and move it to the position 
            closest to the target position where it will fit.
        '''
        if self.selected is not None:
            self.pieces[self.selected].rotateCW()
            self.resetSelectedPosition()

    def flipSelected(self):
        '''
            Flip the selected piece and move it to the position closest to 
            the target position where it will fit.
        '''
        if self.selected is not None:
            self.pieces[self.selected].flip()
            self.resetSelectedPosition()

    def deselectPiece(self):
        '''
            Deselect the currently selected piece.
        '''
        self.selected = None
        for shapeId in self.selectedTkShapes:
            self.boardCanvas.delete(shapeId)
        self.selectedTkShapes = []
        self.resetPiecePreviews()

    def selectPiece(self, i):
        '''
            Select the piece at index `i` in the current remaining piece list.
        '''
        self.deselectPiece()
        piece = self.pieces[i]

        self.selectedTkShapes = [
            self.boardCanvas.create_polygon(
                *pos.polyPoints(self.boardX0, self.boardY0, self.boardCellScale, piece.centerParity), 
                fill='yellow', 
                outline='white', 
                tags='selected'
            ) for pos in piece.cells
        ]
        
        self.selected = i
        self.resetSelectedPosition()
        self.resetPiecePreviews()

    def handlePiecePoolClick(self, event):
        # select the piece that was clicked
        if self.pieces:
            row = int(event.y // self.previewRowHeight)
            column = int(event.x // self.previewColumnWidth)
            try:
                self.selectPiece(row * self.previewColumns + column)
            except IndexError:
                pass

    def deleteShapes(self):
        '''
            Delete all of my shapes on the board and piece canvases.
        '''
        for shapeId in self.boardTkShapes.values():
            self.boardCanvas.delete(shapeId)
        for shapeId in self.selectedTkShapes:
            self.boardCanvas.delete(shapeId)
        for pieceShapes in self.piecePreviewTkShapes:
            for shapeId in pieceShapes:
                self.pieceCanvas.delete(shapeId)
        for textId in self.piecePreviewTkText:
            self.pieceCanvas.delete(textId)

class TkPieceEditor(TkBoardAndPieces):
    def __init__(self, pieces, pieceCounts, boardCanvas, pieceCanvas, board=None, canvasDimensions=None):
        self.cellType = type(pieces[0].cells[0])
        if board is None:
            board = Board.newFromSpaces((self.cellType(x, y) for x in range(-8, 9) for y in range(-8, 9)), self.cellType)
        self.pieceAt = self.cellType(0, 0)

        boardCanvas.bind('<Button-1>',   self.handleBoardClick)
        pieceCanvas.bind('<Button-1>',   self.handlePiecePoolClick)
        boardCanvas.bind('<Button-2>',   self.handleBoardMiddleClick)
        boardCanvas.bind('<MouseWheel>', self.handleBoardMouseWheel)

        self.mode = 0

        super().__init__(board, pieces, pieceCounts, boardCanvas, pieceCanvas, canvasDimensions)

    def reset(self, pieces, pieceCounts, board=None):
        self.deleteShapes()
        self.__init__(pieces, pieceCounts, self.boardCanvas, self.pieceCanvas, board)

    def toggleMode(self):
        self.mode = 1 - self.mode
        self.deselectPiece()

    def piecePreviewColor(self, i):
        return 'red' if i == self.selected else 'green'

    def resetSelectedPosition(self, cell=None):
        self.pieceAt = super().resetSelectedPosition(cell)[1]
        
    def handleBoardClick(self, event):
        cell = self.closestCells(event.x, event.y)[0]
        if self.mode == 0:
            self.togglePieceCell(cell - self.pieceAt)
        else:
            self.toggleBoardCell(cell)

    def togglePieceCell(self, cell):
        '''
            Add or removes the given cell from the currently selected piece.
        '''
        i = self.selected
        if i is not None:
            piece = self.pieces[i]
            try:
                # remove cell from piece
                piece.cells.remove(cell)
            except ValueError:
                # add cell to piece
                piece.cells.append(cell)
            if piece.cells:
                for shapeId in self.selectedTkShapes:
                    self.boardCanvas.delete(shapeId)

                self.selectedTkShapes = [
                    self.boardCanvas.create_polygon(
                        *pos.polyPoints(self.boardX0, self.boardY0, self.boardCellScale, piece.centerParity), 
                        fill='yellow', 
                        outline='white'
                    ) for pos in piece.cells
                ]

                piece.resetBaseBounds()
                self.resetSelectedPosition()
            else:
                piece.cells.append(cell)
            self.resetPiecePreviews()

    def toggleBoardCell(self, cell):
        '''
            Add or remove the given cell from the board.
        '''
        self.board.toggleCell(cell)
        self.redrawBoard()
        if self.selected is not None:
            self.resetSelectedPosition()

    def handleBoardMouseWheel(self, event):
        if event.delta > 0:
            self.rotateSelectedCCW()
        else:
            self.rotateSelectedCW()

    def handleBoardMiddleClick(self, event):
        self.flipSelected()

    def deselectPiece(self):
        if self.selected is not None:
            piece = self.pieces[self.selected]
            piece.recenter()
            piece.resetBaseBounds()
            piece.updatePerimeter()
        super().deselectPiece()

    def newPiece(self):
        '''
            Add a new piece to the pool containing a single cell.
        '''
        self.pieces.append(Piece([self.cellType(0, 0)]))
        self.pieceCounts.append(1)
        self.selectPiece(len(self.pieces) - 1)

    def deleteSelected(self):
        '''
            Remove the selected piece from the pool.
        '''
        i = self.selected
        if i is not None:
            self.deselectPiece()
            del self.pieces[i]
            self.resetPiecePreviews()

    def duplicateSelected(self):
        '''
            Add a copy of the selected piece to the pool.
        '''
        if self.selected is not None:
            selectedPiece = self.pieces[self.selected]
            self.pieces.insert(self.selected + 1, Piece(selectedPiece.cells[:], selectedPiece.centerParity))
            self.pieceCounts.insert(self.selected + 1, self.pieceCounts[self.selected])
            self.resetPiecePreviews()

    def incrementSelectedCount(self):
        '''
            Increment the count of the selected piece in the pool.
        '''
        if self.selected is not None:
            self.pieceCounts[self.selected] += 1
            self.resetPiecePreviews()

    def decrementSelectedCount(self):
        '''
            Decrement the count of the selected piece in the pool.
            Count cannot go below 1.
        '''
        if self.selected is not None:
            self.pieceCounts[self.selected] = max(self.pieceCounts[self.selected] - 1, 1)
            self.resetPiecePreviews()

    def expandBoardX(self):
        '''
            Add an additional column of cells to the board
        '''
        x = max(c.x for c in self.board.allCenters()) + 1
        for y in range(min(c.y for c in self.board.allCenters()),
                       max(c.y for c in self.board.allCenters()) + 1):
            self.board.addCell(self.cellType(x, y))
        self.redrawBoard()
        self.resetSelectedPosition()

    def expandBoardY(self):
        '''
            Add an additional row of cells to the board
        '''
        y = max(c.y for c in self.board.allCenters()) + 1
        for x in range(min(c.x for c in self.board.allCenters()),
                       max(c.x for c in self.board.allCenters()) + 1):
            self.board.addCell(self.cellType(x, y))
        self.redrawBoard()
        self.resetSelectedPosition()

class TkPolyforms(TkBoardAndPieces):
    '''
        Main object class for handling interaction of board and pieces, drawing graphics to canvases and taking user input
    '''
    def __init__(self, board, pieces, pieceCounts, boardCanvas, pieceCanvas, canvasDimensions=None):
        self.fitCells = []
        self.placedTkShapes = {}
        self.allPieces = pieces[:]
        self.fullPieceCounts = pieceCounts[:]

        boardCanvas.bind('<Motion>',         self.handleMove)
        boardCanvas.bind('<Button-1>',       self.handleBoardClick)
        boardCanvas.bind('<Button-2>',       self.handleBoardMiddleClick)
        boardCanvas.bind('<MouseWheel>',     self.handleBoardMouseWheel)
        boardCanvas.bind('<Button-3>',       self.handleBoardRightClick)
        pieceCanvas.bind('<Button-1>',       self.handlePiecePoolClick)
        boardCanvas.bind('<Shift-Button-1>', self.handleBoardShiftClick)
        boardCanvas.bind('<Shift-Button-3>', self.handleBoardShiftRightClick)

        super().__init__(board, pieces, pieceCounts, boardCanvas, pieceCanvas, canvasDimensions)

    def redrawBoard(self):
        super().redrawBoard()
        for pos, shapeId in self.placedTkShapes.items():
            self.boardCanvas.coords(
                shapeId, 
                *flattenCoords(pos.polyPoints(
                    self.boardX0, 
                    self.boardY0, 
                    self.boardCellScale, 
                    self.board.originParity
                ))
            )

    def piecePreviewColor(self, i):
        piece = self.pieces[i]
        fitsInCells = (not self.fitCells) or next(self.fitsInSpace(piece, self.fitCells), None) is not None
        return 'red' if i == self.selected else 'yellow' if fitsInCells else 'black'
    
    def fitsInSpace(self, piece, cells):
        try:
            matchCell = cells[0]
        except IndexError:
            return True
        cellSets = []
        for f in range(2):
            for r in range(matchCell.getNumRotations(self.board.originParity)):
                for pieceCell in piece.cells:
                    # try to match pieceCell to matchCell
                    pos = matchCell - pieceCell
                    if piece.fits(self.board, pos) and all(cell - matchCell + pieceCell in piece.cells for cell in cells[1:]):
                        s = frozenset(pos + c for c in piece.cells)
                        if s not in cellSets:
                            yield matchCell - pieceCell
                            cellSets.append(s)
                piece.rotateCCW()
            piece.flip()
    
    def toggleFitCell(self, cell):
        if cell not in self.fitCells:
            self.boardCanvas.itemconfig(self.boardTkShapes[cell], fill='pink')
            self.fitCells.append(cell)
        else:
            self.boardCanvas.itemconfig(self.boardTkShapes[cell], fill='white')
            self.fitCells.remove(cell)
        self.resetPiecePreviews()

    def clearFitCells(self):
        for cell in self.fitCells:
            self.boardCanvas.itemconfig(self.boardTkShapes[cell], fill='white')
        self.fitCells = []
        self.resetPiecePreviews()

    def handleBoardShiftClick(self, event):
        cell = self.closestCells(event.x, event.y)[0]
        self.toggleFitCell(cell)

    def handleBoardShiftRightClick(self, event):
        self.clearFitCells()

    def handleMove(self, event):
        self.moveTargetPos(event.x, event.y)

    def handleBoardClick(self, event):
        if self.selected is not None:
            self.placeSelected()
        else:
            self.liftPiece()

    def handleBoardMouseWheel(self, event):
        if event.delta > 0:
            self.rotateSelectedCCW()
        else:
            self.rotateSelectedCW()

    def handleBoardMiddleClick(self, event):
        self.flipSelected()

    def handleBoardRightClick(self, event):
        self.deselectPiece()

    def handleKey(self, event):
        c = event.char
        if c == ' ':
            if self.pieces:
                if self.selected is None:
                    self.selectPiece(0)
                else:
                    self.selectPiece((self.selected + 1) % len(self.pieces))
        elif c == 'a':
            self.rotateSelectedCCW()
        elif c == 'd':
            self.rotateSelectedCW()
        elif c == 's':
            self.flipSelected()
        elif c == 'q':
            self.deselectPiece()

    def placeSelected(self, pos=None):
        '''
            Place the selected piece in the position closest to the target 
            position where it will fit.
        '''
        if self.selected is not None:
            if pos is None:
                fits, pos = self.resetSelectedPosition()
                if not fits:
                    return

            selectedPiece = self.pieces[self.selected]
            selectedCount = self.pieceCounts[self.selected]
            if selectedCount == 1:
                selectedPiece.place(self.board, pos)
            else:
                pieceCopy = Piece(selectedPiece.cells, selectedPiece.centerParity)
                pieceCopy.place(self.board, pos)
                selectedPiece = pieceCopy
            
            # random color
            # color = from_hsv((
            #     random.uniform(0.0, 1.0), 
            #     random.uniform(0.5, 1.0), 
            #     random.uniform(0.5, 1.0)
            # ))
            # color based on pieces left
            color = from_hsv((
                sum(self.pieceCounts) / 50, 
                random.uniform(0.5, 1.0), 
                random.uniform(0.5, 1.0)
            ))

            # place shapes on the board
            for cell, shapeId in zip(selectedPiece.cells, self.selectedTkShapes):
                self.boardCanvas.itemconfig(shapeId, fill=color, tags='placed')
                self.placedTkShapes[pos + cell] = shapeId

            # subtract from count
            # if only 1 left, remove it
            if self.pieceCounts[self.selected] == 1:
                del self.pieces[self.selected]
                del self.pieceCounts[self.selected]
            else:
                self.pieceCounts[self.selected] -= 1
            
            self.selected = None
            self.selectedTkShapes = []
            self.resetPiecePreviews()
            return selectedPiece

    def liftPiece(self, piece=None, i=None):
        '''
            If the closest cell to the target position contains a piece, 
            remove it from the board and select it.
        '''
        if piece is None:
            targetX, targetY = self.targetPos
            closestCell = self.closestCells(targetX, targetY)[0]
            piece = self.board.spaces[closestCell]
        if piece:
            # remove shapes of placed piece from board
            for cell in piece.cells:
                self.boardCanvas.delete(self.placedTkShapes[piece.pos + cell])
            
            # remove piece from board
            piece.lift()

            if i is not None:
                if i < len(self.pieces) and self.pieces[i] == piece:
                    self.pieces[i].cells = piece.cells
                    self.pieces[i].centerParity = piece.centerParity
                    self.pieceCounts[i] += 1
                else:
                    self.pieces.insert(i, piece)
                    self.pieceCounts.insert(i, 1)
            else:
                i = 0
                for j, p in enumerate(self.pieces):
                    if p == piece:
                        self.pieces[j].cells = piece.cells
                        self.pieces[j].centerParity = piece.centerParity
                        self.pieceCounts[j] += 1
                        i = j
                        break
                else:
                    self.pieces.insert(i, piece)
                    self.pieceCounts.insert(i, 1)
            self.selectPiece(i)
            self.resetPiecePreviews()

    def shufflePieces(self):
        '''
            Shuffle the remaining pieces.
        '''
        shuffledInds = list(range(len(self.pieces)))
        random.shuffle(shuffledInds)
        self.pieces = [self.pieces[i] for i in shuffledInds]
        self.pieceCounts = [self.pieceCounts[i] for i in shuffledInds]
        self.deselectPiece()

    def liftAll(self):
        '''
            Remove all pieces from the board.
        '''
        for c in self.board.spaces:
            piece = self.board.spaces[c]
            if piece:
                self.liftPiece(piece)
        self.deselectPiece()

    def solve(self):
        '''
            General DFS solver. Guaranteed to find a solution if one exists. 
            Works for any cell type, board and set of pieces. This places and
            removes pieces from the board, but does not remove pieces that were
            already placed when it started. It will leave the board in a solved
            state if a solution is found, otherwise it will leave the board how
            it found it.

            This is a generator that does an empty `yield` whenever the screen
            should be updated.
        '''
        pieceStack = []
        # set cellsLeft to all cells on the edge of the board or adjacent to an existing piece
        cellsLeft = set()
        for s, p in self.board.spaces.items():
            if not p:
                for s2 in s.edgeNeighbors(self.board.originParity):
                    if (s2 not in self.board.spaces) or (self.board.spaces[s2]):
                        cellsLeft.add(s)
        mostPieces = 0
        
        cell = None
        posGen = None
        i = 0
        checkFirst = set()
        while cellsLeft and self.pieces:
            if cell is None:
                # get cell that admits fewest number of piece orientations
                minPossibilities = inf
                for c in chain(checkFirst, (c for c in cellsLeft if c not in checkFirst)):
                    possibilities = 0
                    for p in self.pieces:
                        for _ in self.fitsInSpace(p, [c]):
                            possibilities += 1
                            if possibilities >= minPossibilities:
                                break
                        if possibilities >= minPossibilities:
                            break
                    if possibilities == 0:
                        i = len(self.pieces)
                        break
                    elif possibilities < minPossibilities:
                        cell = c
                        minPossibilities = possibilities
            while i < len(self.pieces):
                piece = self.pieces[i]
                # check piece i in this cell
                if posGen is None:
                    posGen = self.fitsInSpace(piece, [cell])
                pos = next(posGen, None)
                if pos is not None:
                    yield # update screen
                    # place the piece in the current orientation
                    self.selectPiece(i)
                    self.resetSelectedPosition(pos)
                    p = self.placeSelected(pos)
                    pieceStack.append((cell, i, p, posGen, cellsLeft.copy()))
                    # update cells left
                    for c in p.cells:
                        try:
                            cellsLeft.remove(p.pos + c)
                        except KeyError:
                            pass
                    checkFirst = set(pos + c for c in p.neighboringCells() if self.board.spaces.get(pos + c, 1) is None)
                    cellsLeft.update(checkFirst)
                    # ---- optional additional visuals / stats:
                    # for shapeId in self.boardTkShapes.values():
                    #     self.boardCanvas.itemconfig(shapeId, fill='white')
                    # for c in cellsLeft:
                    #     self.boardCanvas.itemconfig(self.boardTkShapes[c], fill='pink')
                    # for c in checkFirst:
                    #     self.boardCanvas.itemconfig(self.boardTkShapes[c], fill='yellow')
                    # if len(pieceStack) > mostPieces:
                    #     mostPieces = len(pieceStack)
                    #     print(f"Most pieces placed: {mostPieces} / {mostPieces + len(self.pieces)}")
                    # yield # update screen
                    i = 0
                    cell = None
                    posGen = None
                    break
                posGen = None
                i += 1
            else:
                # hit a dead end, remove last piece placed
                cell, i, p, posGen, cellsLeft = pieceStack.pop()
                self.liftPiece(p, i)
                piece = self.pieces[i]
                self.deselectPiece()
                # yield # update screen

class MainApplication(object):
    def __init__(self, window, pieces, pieceCounts, board):
        self.parent = window

        window.columnconfigure(0, weight=1)
        window.columnconfigure(1, weight=2)

        windowWidth = window.winfo_width()
        windowHeight = window.winfo_height()
        boardCanvasWidth = windowWidth * 2 // 3
        pieceCanvasWidth = windowWidth // 3

        # create the canvases
        self.boardCanvas = tk.Canvas(window, width=boardCanvasWidth, height=windowHeight, bg='black')
        self.boardCanvas.grid(column=1, row=0)
        self.pieceCanvas = tk.Canvas(window, width=pieceCanvasWidth, height=windowHeight, bg='gray')
        self.pieceCanvas.grid(column=0, row=0)
        window.update()

        self.Poly = TkPolyforms(
            board, 
            pieces, pieceCounts, 
            self.boardCanvas, self.pieceCanvas, 
            canvasDimensions=(
                boardCanvasWidth, windowHeight,
                pieceCanvasWidth, windowHeight
            )
        )

        self.solving = False
        self.solveGen = None
        def startSolve():
            self.solving = True
            self.solveMenu.entryconfigure(0, label='Stop solving')
            # disable piece-moving functions
            self.piecesMenu.entryconfigure('Shuffle remaining', state=tk.DISABLED)
            self.piecesMenu.entryconfigure('Remove all', state=tk.DISABLED)
            self.solveGen = self.Poly.solve()
            animate()
        def stopSolve():
            self.solving = False
            self.solveMenu.entryconfigure(0, label='Start solving')
            # enable piece-moving functions
            self.piecesMenu.entryconfigure('Shuffle remaining', state=tk.NORMAL)
            self.piecesMenu.entryconfigure('Remove all', state=tk.NORMAL)
        def toggleSolve():
            if self.solving:
                stopSolve()
            else:
                startSolve()
        def animate():
            if self.solving:
                try:
                    self.solveGen.__next__()
                    window.after(1, animate)
                except StopIteration:
                    print('Found solution')
                    stopSolve()
                except IndexError:
                    print('No solution')
                    stopSolve()

        # set up the menu bar
        menuBar = tk.Menu(window)
        window.config(menu=menuBar)

        # menu bar callback functions
        def menuNew():
            stopSolve()
            win = tk.Toplevel()
            win.geometry('1125x750+600+400')
            win.update()
            PieceEditorApplication(
                win, 
                [piece.copy() for piece in self.Poly.allPieces], 
                self.Poly.fullPieceCounts[:], 
                self.Poly.board.emptyCopy()
            ).pack()

        def menuOpen():
            stopSolve()
            print('Opening')
            filename = filedialog.askopenfilename()
            print('Selected', filename)

        def menuSave():
            stopSolve()
            print('Saving')

        def menuSaveAs():
            stopSolve()
            print('Save as')

        self.fileMenu = tk.Menu(menuBar)
        # TODO file operations not implemented
        # menuBar.add_cascade(menu=self.fileMenu, label='File')

        self.fileMenu.add_command(label='New session...', command=menuNew)
        self.fileMenu.add_command(label='Open session...', command=menuOpen)
        self.fileMenu.add_command(label='Save session', command=menuSave)
        self.fileMenu.add_command(label='Save session as...', command=menuSaveAs)

        self.piecesMenu = tk.Menu(menuBar)
        menuBar.add_cascade(menu=self.piecesMenu, label='Pieces')

        self.piecesMenu.add_command(label='Shuffle remaining', command=self.Poly.shufflePieces)
        self.piecesMenu.add_command(label='Remove all', command=self.Poly.liftAll)

        self.solveMenu = tk.Menu(menuBar)
        menuBar.add_cascade(menu=self.solveMenu, label='Solve')

        self.solveMenu.add_command(label='Start solving', command=toggleSolve)

        # bind resize
        def onConfigure(event):
            if event.widget == self.parent:
                self.resizeCanvases(event.width, event.height)
        window.bind('<Configure>', onConfigure)
        window.bind('<KeyPress>', self.Poly.handleKey)

        self.resizeCanvases(window.winfo_width(), window.winfo_height())

    def resizeCanvases(self, windowWidth, windowHeight):
        self.boardCanvas.config(width=2 * windowWidth // 3, height=windowHeight)
        self.pieceCanvas.config(width=windowWidth // 3, height=windowHeight)
        self.Poly.updateCanvases()

class PieceEditorApplication(tk.Frame):
    def __init__(self, parent, pieces, pieceCounts, board, *args, **kwargs):
        super().__init__(parent, *args, **kwargs)
        self.parent = parent
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=2)
        self.columnconfigure(2, weight=4)

        windowWidth = self.parent.winfo_width()
        windowHeight = self.parent.winfo_height()
        pieceCanvasWidth = windowWidth * 2 // 7
        boardCanvasWidth = windowWidth * 4 // 7

        # set up canvases
        self.pieceCanvas = tk.Canvas(self, width=pieceCanvasWidth, height=windowHeight, bg='gray')
        self.pieceCanvas.grid(row=0, column=1)
        self.boardCanvas = tk.Canvas(self, width=boardCanvasWidth, height=windowHeight, bg='black')
        self.boardCanvas.grid(row=0, column=2)
        parent.update()

        # initialize piece editor object
        self.pieceEditor = TkPieceEditor(
            pieces, 
            pieceCounts, 
            self.boardCanvas, 
            self.pieceCanvas, 
            board,
            canvasDimensions=(
                boardCanvasWidth, windowHeight, 
                pieceCanvasWidth, windowHeight
            )
        )

        # set up panel frame with buttons
        panelFrame = ttk.Frame(self)
        
        def selectCellTypeDialog():
            cellTypeDialog = tk.Toplevel()
            cellTypeDialog.geometry('+600+400')
            cellTypeDialog.title('Select a Cell Type')
            ttk.Label(cellTypeDialog, text='Select a Cell Type').pack()
            cellTypeVar = tk.StringVar(value='Cartesian')
            for option in CELL_TYPES:
                ttk.Radiobutton(cellTypeDialog, text=option, variable=cellTypeVar, value=option).pack()

            def confirm():
                cellTypeDialog.destroy()
                self.cellType = CELL_TYPES[cellTypeVar.get()]
                self.pieceEditor.reset([Piece([self.cellType(0, 0)])], None)

            ttk.Button(cellTypeDialog, text='Confirm', command=confirm).pack()
            ttk.Button(cellTypeDialog, text='Cancel', command=cellTypeDialog.destroy).pack()

        newPieces = ttk.Button(
            panelFrame, 
            text='New Pieces', 
            command=selectCellTypeDialog
        )
        newPieces.pack()

        def loadPiecesClicked():
            filename = filedialog.askopenfilename()
            print('Selected', filename)
            pieces, counts = piecesFromFile(filename)
            self.pieceEditor.deleteShapes()
            self.pieceEditor = TkPieceEditor(pieces, counts, self.boardCanvas, self.pieceCanvas)
        loadFile = ttk.Button(
            panelFrame, 
            text='Load Pieces...', 
            command=loadPiecesClicked
        )
        loadFile.pack()

        def savePiecesClicked():
            filename = filedialog.asksaveasfilename()
            savePiecesToFile(self.pieceEditor.pieces, self.pieceEditor.pieceCounts, filename)
        ttk.Button(
            panelFrame, 
            text='Save pieces...', 
            command=savePiecesClicked
        ).pack()

        ttk.Button(
            panelFrame, 
            text='Add Piece', 
            command=self.pieceEditor.newPiece
        ).pack()
        ttk.Button(
            panelFrame, 
            text='Duplicate piece', 
            command=self.pieceEditor.duplicateSelected
        ).pack()
        ttk.Button(
            panelFrame, 
            text='+ Count', 
            command=self.pieceEditor.incrementSelectedCount
        ).pack()
        ttk.Button(
            panelFrame, 
            text='- Count', 
            command=self.pieceEditor.decrementSelectedCount
        ).pack()
        ttk.Button(
            panelFrame, 
            text='Delete Piece', 
            command=self.pieceEditor.deleteSelected
        ).pack()

        def toggleModeClicked():
            self.pieceEditor.toggleMode()
            if self.pieceEditor.mode:
                self.toggleButton.config(text='Switch to Editing Pieces')
            else:
                self.toggleButton.config(text='Switch to Editing Board')
        self.toggleButton = ttk.Button(
            panelFrame, 
            text='Switch to Editing Board', 
            command=toggleModeClicked
        )
        self.toggleButton.pack()
        
        def expandBoardClicked():
            self.pieceEditor.expandBoardX()
            self.pieceEditor.expandBoardY()
        ttk.Button(
            panelFrame,
            text='Expand Board',
            command=expandBoardClicked
        ).pack()

        panelFrame.grid(row=0, column=0)

        # bind resize
        def onConfigure(event):
            if event.widget == self.parent:
                self.resizeCanvases(event.width, event.height)
        self.parent.bind('<Configure>', onConfigure)

    def resizeCanvases(self, windowWidth, windowHeight):
        self.boardCanvas.config(width=4 * windowWidth // 7, height=windowHeight)
        self.pieceCanvas.config(width=2 * windowWidth // 7, height=windowHeight)
        self.pieceEditor.updateCanvases()

CELL_TYPES = {
    'Cartesian': CartesianCell,
    'Hexagonal': HexagonalCell,
    'Triangular': TriangularCell,
    'Bolo': QuarterSquareCell,
    'Pythagorean': PythagoreanCell,
    'Kagome': KagomeCell
}

BOARD_PRESETS = {
    CartesianCell: {
        'Rectangle': Board.rectangularBoard
    },
    HexagonalCell: {
        'Parallelogram': Board.hexParallelogramBoard,
        'Triangle': Board.hexTriangleBoard
    },
    TriangularCell: {
        'Rectangle': Board.triRectBoard,
        'Parallelogram': Board.triParallelogramBoard,
        'Triangle': Board.triTriangleBoard
    },
    QuarterSquareCell: {
        'Rectangle': Board.boloRectangleBoard
    },
    KagomeCell: {
        'Rectangle': Board.kagomeBoard
    },
    PythagoreanCell: {
        'Rectangle': Board.pythagoreanBoard
    }
}

def main():
    parser = ArgumentParser()
    parser.add_argument(
        '-p', '--pieces', 
        default=os.path.join('pieces', 'Cartesian', 'pentominoes.txt'), 
        help='Piece file',
        dest='pieces'
    )
    parser.add_argument(
        '-b', '--board', 
        nargs='*', 
        default=['Cartesian', 'Rectangle', '10', '6'], 
        help='Board specification. This is at least 3 arguments separated by spaces: piece type, board shape, then shape arguments',
        dest='board'
    )
    args = parser.parse_args()

    # load pieces
    try:
        P, counts = piecesFromFile(args.pieces)
    except:
        print(f'Could not read piece file {args.pieces}')
        return
    pieceCellType = P[0].cellType
    
    # create board
    try:
        boardCellType = CELL_TYPES[args.board[0]]
    except KeyError:
        print(f'Unrecognized piece type "{args.board[0]}"')
        return
    
    if boardCellType != pieceCellType:
        print(f'Cell type for pieces ({pieceCellType}) and board ({boardCellType}) must be the same')
        return

    try:
        boardShape = BOARD_PRESETS[boardCellType][args.board[1]]
    except KeyError:
        print(f'Unrecognized board shape for {args.board[0]} cells "{args.board[1]}"')
        return
    
    try:
        B = boardShape(*map(int, args.board[2:]))
    except TypeError:
        print(f'Wrong number of arguments for {args.board[0]} {args.board[1]} board')
        return

    # set up the window
    if os.name == "nt":
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(2)

    # ---- board testing
    # B = Board.rectangularBoard(15, 15)
    # for x in range(3, 13, 2):
    #     for y in range(5, 11, 2):
    #         del B.spaces[CartesianCell(x, y)]
    # P = piecesFromFile('pieces\\Cartesian\\hexominoes.txt')

    # B = Board.rectangularBoard(15, 15)
    # for c in [3, 7, 11]:
    #     B.removeCell(CartesianCell(c, c))
    #     B.removeCell(CartesianCell(c + 1, c + 1))
    #     B.removeCell(CartesianCell(c + 1, c - 1))
    #     B.removeCell(CartesianCell(c - 1, c + 1))
    #     B.removeCell(CartesianCell(c - 1, c - 1))
    # P = piecesFromFile('pieces\\Cartesian\\hexominoes.txt')

    # B = Board.rectangularBoard(43, 19)
    # for x in [0, 42]:
    #     for y in range(0, 20, 2):
    #         B.removeCell(CartesianCell(x, y), hole=False)
    # for y in [0, 18]:
    #     for x in range(0, 44, 2):
    #         B.removeCell(CartesianCell(x, y), hole=False)
    # B.removeCell(CartesianCell(21, 9))
    # P = piecesFromFile('pieces\\Cartesian\\heptominoes.txt')

    # B = Board.hexTriangleBoard(31)
    # B.removeCell(HexagonalCell(10, 10))
    # B.removeCell(HexagonalCell(9, 12))
    # B.removeCell(HexagonalCell(9, 9))
    # B.removeCell(HexagonalCell(12, 9))
    # P = piecesFromFile('pieces\\Hexagonal\\hexahexes.txt', cellType=HexagonalCell)

    # B = Board.hexParallelogramBoard(36, 3)
    # B.spaces[HexagonalCell(-1, 2)] = None
    # B.spaces[HexagonalCell(36, 0)] = None
    # P = piecesFromFile('pieces\\Hexagonal\\pentahexes.txt', cellType=HexagonalCell)

    # B = Board.boloRectangleBoard(7, 7)
    # P, counts = piecesFromFile(os.path.join('pieces', 'Quarter Square', '3_and_half_ominoes.txt'))

    # B = Board.boloRectangleBoard(15, 5)
    # P = piecesFromFile('pieces\\Quarter Square\\pentabolos.txt', cellType=QuarterSquareCell)
    # P = polyabolos(6)
    # savePiecesToFile(P, 'pieces\\Quarter Square\\hexabolos.txt')

    # B = Board.kagomeBoard(15, 15)
    # P = piecesFromFile('pieces\\Kagome\\tetrakagomes.txt', cellType=KagomeCell)

    # B = Board.fromSpaces([PythagoreanCell(x, y) for x in range(57) for y in range(16)], 1)
    # P = [Piece([PythagoreanCell(0, 0)], centerParity=0), Piece([PythagoreanCell(0, 0)], centerParity=1)]

    # for _ in range(1):
    #     P = expandPieces(P)

    # P = [p for p in P if sum(1 for c in p.cells if c.getParity(p.centerParity) == 0) == sum(1 for c in p.cells if c.getParity(p.centerParity) == 1)]
    
    # parityCount = {}
    # for piece in P:
    #     for c in piece.cells:
    #         parity = c.getParity(piece.centerParity)
    #         parityCount[parity] = parityCount.get(parity, 0) + 1
    # print('Piece parities:', parityCount)
    # parityCount = {}
    # for c in B.spaces:
    #     parity = c.getParity(B.originParity)
    #     parityCount[parity] = parityCount.get(parity, 0) + 1
    # print('Board parities:', parityCount)

    P.sort(key=lambda p : -p.perimeter)

    for piece in P:
        piece.recenter()

    root = tk.Tk()

    root.geometry('1125x750+600+400')
    root.title('Polyforms')
    
    root.option_add('*tearOff', tk.FALSE)
    root.update()

    app = MainApplication(root, P, counts, B)
    #app.pack(fill='both', expand=True)
    root.mainloop()

if __name__ == '__main__':
    main()