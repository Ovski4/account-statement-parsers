import sys
import re
sys.path.append('./modules')
from pdfminer.encodingdb import EncodingDB
from transactions import compute_balance

class BoursoramaStatementParser:

    '''
    One entry per statement layout. To support a new one, add an entry and a fixture.

    balanceLabelX0 is where the 'SOLDE AU :' cell starts. It is printed once per statement, on the
    first page, and is what tells the layouts apart.

    columns are acceptance windows: a cell belongs to a column when it falls entirely inside that
    column's window. They are drawn in the empty space around each column, they are not the extents
    of the text. Those were measured on three 2021 statements: date 46.2 to 87.7, label 94.8 to
    296.6, value date 375.0 to 416.6, debit 448.2 to 479.8, credit 515.4 to 546.4.
    The spacing between the columns differs from one layout to the other, so moving every window by
    a single offset, as Fortuneo does, is not enough. The 2021 debits fall inside the 2020 credit
    window: with the wrong layout, expenses are read as income.

    hasGarbledText tells that the text has to go through repairText.
    '''
    LAYOUTS = [
        {
            'name': '2020',
            'balanceLabelX0': 252,
            'hasGarbledText': False,
            'columns': {
                'date': {'x0': 32, 'x1': 81},
                'label': {'x0': 82, 'x1': 275},
                'debit': {'x0': 310, 'x1': 446},
                'credit': {'x0': 453, 'x1': 536}
            }
        },
        {
            'name': '2021',
            'balanceLabelX0': 327,
            'hasGarbledText': True,
            'columns': {
                'date': {'x0': 44, 'x1': 90},
                'label': {'x0': 92, 'x1': 370},
                'debit': {'x0': 422, 'x1': 487},
                'credit': {'x0': 489, 'x1': 555}
            }
        }
    ]

    '''
    How far the 'SOLDE AU :' cell can be from a layout's balanceLabelX0, in PDF points.
    '''
    BALANCE_LABEL_TOLERANCE = 5

    OPENING_BALANCE_LABEL = 'SOLDE AU :'
    CLOSING_BALANCE_LABEL = 'Nouveau solde'

    '''
    The fonts of the 2021 statements hold Windows-1252 bytes but do not say so, and pdfminer decodes
    them with its default, Adobe StandardEncoding: the byte of 'é' comes out as 'Ø', the one of 'è'
    as 'Ł', the one of an apostrophe as '’'. This maps each character of that encoding back to the
    Windows-1252 character of the same byte. Bytes that StandardEncoding leaves undefined come out as
    '(cid:N)' instead, see repairText.
    '''
    GARBLED_CHARACTERS = {
        ord(character): bytes([code]).decode('cp1252')
        for code, character in EncodingDB.std2unicode.items()
    }

    def __init__(self, lines):
        self.lines = lines
        self.account = None
        # parse() detects the actual layout, this is only a default for lines classified without it
        self.columnBoundaries = BoursoramaStatementParser.LAYOUTS[0]['columns']

    def parse(self):
        transactions = []

        layout = self.detectLayout()
        self.columnBoundaries = layout['columns']
        lines = self.prepareLines(layout)

        for index, line in enumerate(lines):
            if self.isBankAccountLine(line):
                self.account = self.extractBankAccount(line)
                continue

            if self.isDebitLine(line):
                transactions.append(self.extractTransaction(index, lines, 'debit'))
                continue

            if self.isCreditLine(line):
                transactions.append(self.extractTransaction(index, lines, 'credit'))

        self.validateAgainstStatementBalance(lines, transactions)

        return transactions

    '''
    Returns the cells of the opening balance row: the 'SOLDE AU :' label, the date and the amount.
    '''
    def findOpeningBalanceWords(self):
        for line in self.lines:
            for index, word in enumerate(line):
                if word['value'] == BoursoramaStatementParser.OPENING_BALANCE_LABEL:
                    return line[index:]

        raise Exception(
            'Could not find the "%s" cell needed to detect the statement layout. This is not a '
            'Boursorama statement, or its layout changed.'
            % BoursoramaStatementParser.OPENING_BALANCE_LABEL
        )

    def detectLayout(self):
        return self.getLayoutFromBalanceLabelX0(self.findOpeningBalanceWords()[0]['x0'])

    def getLayoutFromBalanceLabelX0(self, x0):
        for layout in BoursoramaStatementParser.LAYOUTS:
            if abs(x0 - layout['balanceLabelX0']) <= BoursoramaStatementParser.BALANCE_LABEL_TOLERANCE:
                return layout

        raise Exception(
            'Unknown Boursorama statement layout: the "%s" cell starts at x0 %.2f, known layouts '
            'have it at %s.'
            % (
                BoursoramaStatementParser.OPENING_BALANCE_LABEL,
                x0,
                ', '.join(
                    '%d (%s)' % (layout['balanceLabelX0'], layout['name'])
                    for layout in BoursoramaStatementParser.LAYOUTS
                )
            )
        )

    '''
    Returns new lines, the ones given to the constructor are left untouched.
    '''
    def prepareLines(self, layout):
        lines = self.lines

        if layout['hasGarbledText']:
            lines = [
                [{**word, 'value': self.repairText(word['value'])} for word in line]
                for line in lines
            ]

        return [self.mergeLabelWords(line) for line in lines]

    '''
    The characters are mapped back before the '(cid:N)' are decoded, otherwise a decoded character
    that also exists in StandardEncoding, such as a typographic apostrophe, would be mapped again.
    '''
    def repairText(self, value):
        value = value.translate(BoursoramaStatementParser.GARBLED_CHARACTERS)

        return re.sub(r'\(cid:(\d+)\)', self.decodeCid, value)

    def decodeCid(self, match):
        try:
            return bytes([int(match.group(1))]).decode('cp1252')
        except ValueError:
            # not a byte, or one that Windows-1252 does not define: leave it visible in the label
            return match.group(0)

    '''
    pdfminer often splits a label in several cells. Merging them gives every transaction line its 4
    cells back, and every label continuation line its single one.
    The account line is left alone: the account number cells are in the label column as well.
    '''
    def mergeLabelWords(self, line):
        if self.isBankAccountLine(line):
            return line

        mergedLine = []
        for word in line:
            if mergedLine and self.isLabelWord(word) and self.isLabelWord(mergedLine[-1]):
                previousWord = mergedLine[-1]
                mergedLine[-1] = {
                    **previousWord,
                    'value': previousWord['value'] + ' ' + word['value'],
                    'x1': word['x1']
                }
            else:
                mergedLine.append(word)

        return mergedLine

    def isLabelWord(self, word):
        return self.wordIsWithinBoundaries(word, self.columnBoundaries['label'])

    def isDateWord(self, word):
        return self.wordIsWithinBoundaries(word, self.columnBoundaries['date']) and self.isDate(word['value'])

    def isDebitWord(self, word):
        return self.wordIsWithinBoundaries(word, self.columnBoundaries['debit'])

    def isCreditWord(self, word): 
        return self.wordIsWithinBoundaries(word, self.columnBoundaries['credit'])

    def wordIsWithinBoundaries(self, word, boundary):
        return word['x0'] >= boundary['x0'] and word['x1'] <= boundary['x1']

    def isDebitLine(self, line):
        if len(line) != 4:
            return False

        if self.isDateWord(line[0]) and self.isLabelWord(line[1]) and self.isDebitWord(line[3]):
            return True

        return False

    def isCreditLine(self, line):
        if len(line) != 4:
            return False

        if self.isDateWord(line[0]) and self.isLabelWord(line[1]) and self.isCreditWord(line[3]):
            return True

        return False

    def isDate(self, value):
        dateRegex = r'\d{1,2}\/\d{2}\/\d{4}'
        return bool(re.match(dateRegex, value))

    def isDateWithoutLeadingZero(self, value):
        dateRegex = r'\d{1}\/\d{2}\/\d{4}'
        return bool(re.match(dateRegex, value))

    '''
    Only the first 6 cells are checked: the end of the line (period, authorised overdraft, page
    number) is split differently from one page to the other, for a total of 10 to 12 cells.
    '''
    def isBankAccountLine(self, line):
        if len(line) < 6:
            return False

        if (self.isDate(line[0]['value']) and
            line[1]['value'].isdigit() and
            line[2]['value'].isdigit() and
            line[3]['value'].isdigit() and
            line[4]['value'].isdigit() and
            (not line[5]['value'].isdigit())):
            return True

        return False

    def extractBankAccount(self, line):
        return line[1]['value'] + ' ' + line[2]['value'] + ' ' + line[3]['value'] + ' ' + line[4]['value']

    def extractAmount(self, value):
        return float(value.replace('.', '').replace(',', '.'))

    def extractTransaction(self, lineIndex, lines, transactionType):

        value = self.extractAmount(lines[lineIndex][3]['value'])

        date = lines[lineIndex][0]['value']
        if self.isDateWithoutLeadingZero(date):
            date = '0' + date

        transaction = {
            'account': self.account,
            'date': date,
            'label': lines[lineIndex][1]['value'],
            'value': value if transactionType == 'credit' else -value
        }

        startIndex = lineIndex + 1
        for line in lines[startIndex:]:
            if len(line) == 1 and self.isLabelWord(line[0]):
                transaction['label'] = transaction.get('label') + ' - ' + line[0]['value']
            else:
                break

        return transaction

    def extractOpeningBalance(self):
        return self.extractAmount(self.findOpeningBalanceWords()[-1]['value'])

    '''
    On the 2021 layout the bank fees amounts, printed just below, are grouped on the same line:
    the closing balance is the highest amount (y0 is the top of the cell).
    '''
    def extractClosingBalance(self, lines):
        for line in reversed(lines):
            if len(line) > 1 and line[0]['value'].startswith(BoursoramaStatementParser.CLOSING_BALANCE_LABEL):
                return self.extractAmount(max(line[1:], key = lambda word: word['y0'])['value'])

        raise Exception(
            'Could not find the closing balance ("%s") needed to check the parsed transactions. '
            'The statement layout changed, the transactions cannot be trusted.'
            % BoursoramaStatementParser.CLOSING_BALANCE_LABEL
        )

    '''
    A debit and a credit row only differ by the x position of the amount, and a row whose cells
    moved is skipped, both silently. The statement prints its own balances, use them to turn that
    into a loud failure.

    Limit: how an overdraft is printed is unknown, no sample statement has a negative balance. Both
    balances are read as printed. If a negative one turns out to be printed without a minus sign,
    the statement will be rejected here even though its transactions are right.
    '''
    def validateAgainstStatementBalance(self, lines, transactions):
        openingBalance = self.extractOpeningBalance()
        closingBalance = self.extractClosingBalance(lines)

        computed = compute_balance(transactions)
        expected = closingBalance - openingBalance

        if abs(computed - expected) >= 0.005:
            raise Exception(
                'Parsed transactions do not match the statement balance. Expected %.2f '
                '(closing balance %.2f - opening balance %.2f), got %.2f from %d transactions '
                '(difference: %.2f). A transaction was probably missed, duplicated, or '
                'classified as debit instead of credit.'
                % (expected, closingBalance, openingBalance, computed, len(transactions), computed - expected)
            )
