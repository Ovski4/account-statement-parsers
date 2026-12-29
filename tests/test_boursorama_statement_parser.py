import copy
import json
import pytest

from boursorama_statement_parser import BoursoramaStatementParser
from pdf_parser import PdfParser

from releve_boursorama_1 import boursorama_lines_1
from releve_boursorama_2 import boursorama_lines_2
from releve_boursorama_3 import boursorama_lines_3

def testParse():

    parser = BoursoramaStatementParser(boursorama_lines_1)
    transactions = parser.parse()
    with open('./tests/files/expected-results-boursorama-1.json') as file:
        expectedData = json.loads(file.read())
    assert transactions == expectedData

    parser = BoursoramaStatementParser(boursorama_lines_2)
    transactions = parser.parse()
    with open('./tests/files/expected-results-boursorama-2.json') as file:
        expectedData = json.loads(file.read())
    assert transactions == expectedData

def testIsLabelWord():

    lines = [
        { 'value': 'VIR VIREMENT CREATION COMPTE', 'x0': 82.8, 'y0': 500.86, 'x1': 217.2, 'y1': 492.45},
        {'value': 'BOURSORAMA', 'x0': 82.8, 'y0': 488.86, 'x1': 145.2, 'y1': 480.45},
        {'value': 'BRS80', 'x0': 82.8, 'y0': 476.86, 'x1': 111.6, 'y1': 468.45},
        {'value': 'Réf : DDDDFRPP847C0120230829105811111', 'x0': 82.8, 'y0': 392.86, 'x1': 274.8, 'y1': 384.45},
        {'value': 'Nouveau solde en EUR :', 'x0': 158.4, 'y0': 208.85, 'x1': 262.42, 'y1': 198.14},
        {'value': '2.553,00', 'x0': 439.2, 'y0': 206.86, 'x1': 535.2, 'y1': 198.45}
    ]

    parser = BoursoramaStatementParser(lines)
    assert parser.isLabelWord(lines[0]) == True
    assert parser.isLabelWord(lines[1]) == True
    assert parser.isLabelWord(lines[2]) == True
    assert parser.isLabelWord(lines[3]) == True
    assert parser.isLabelWord(lines[4]) == True
    assert parser.isLabelWord(lines[5]) == False

def testIsDateWord():

    lines = [
        {'value': '18/08/2020', 'x0': 32.4, 'y0': 500.86, 'x1': 80.4, 'y1': 492.45},
        {'value': '18/08/2020', 'x0': 306.0, 'y0': 500.86, 'x1': 354.0, 'y1': 492.45},
        {'value': '2.553,00', 'x0': 439.2, 'y0': 206.86, 'x1': 535.2, 'y1': 198.45}
    ]

    parser = BoursoramaStatementParser(lines)
    assert parser.isDateWord(lines[0]) == True
    assert parser.isDateWord(lines[1]) == False
    assert parser.isDateWord(lines[2]) == False

def testIsDebitLine():
    line = [{
		'value': '1/10/2020',
		'x0': 32.4,
		'y0': 500.86,
		'x1': 80.4,
		'y1': 492.45
	}, {
		'value': 'CARTE 30/09/20 44 BIOCOOP CB*5993',
		'x0': 82.8,
		'y0': 500.86,
		'x1': 274.8,
		'y1': 492.45
	}, {
		'value': '1/10/2020',
		'x0': 306.0,
		'y0': 500.86,
		'x1': 354.0,
		'y1': 492.45
	}, {
		'value': '9,75',
		'x0': 363.6,
		'y0': 500.86,
		'x1': 445.2,
		'y1': 492.45
	}]

    parser = BoursoramaStatementParser([line])
    assert parser.isDebitLine(line) == True


def testIsDebitWord():

    lines = [
        {'value': '1.473,00', 'x0': 453.6, 'y0': 464.86, 'x1': 535.2, 'y1': 456.45},
        {'value': '9,75', 'x0': 363.6, 'y0': 500.86, 'x1': 445.2, 'y1': 492.45}
    ]

    parser = BoursoramaStatementParser(lines)
    assert parser.isDebitWord(lines[0]) == False
    assert parser.isDebitWord(lines[1]) == True


def testIsCreditWord():

    lines = [
        {'value': '18/08/2020', 'x0': 32.4, 'y0': 500.86, 'x1': 80.4, 'y1': 492.45},
        {'value': '1.473,00', 'x0': 453.6, 'y0': 464.86, 'x1': 535.2, 'y1': 456.45}
    ]

    parser = BoursoramaStatementParser(lines)
    assert parser.isCreditWord(lines[0]) == False
    assert parser.isCreditWord(lines[1]) == True

def testIsCreditLine():
    line = [
        {
            'value': '31/08/2020',
            'x0': 32.4,
            'y0': 416.86,
            'x1': 80.4,
            'y1': 408.45
        }, {
            'value': 'VIR SEPA MLLE DEBONARD HELENE',
            'x0': 82.8,
            'y0': 416.86,
            'x1': 217.2,
            'y1': 408.45
        }, {
            'value': '31/08/2020',
            'x0': 306.0,
            'y0': 416.86,
            'x1': 354.0,
            'y1': 408.45
        }, {
            'value': '700,00',
            'x0': 453.6,
            'y0': 416.86,
            'x1': 535.2,
            'y1': 408.45
        }
    ]

    parser = BoursoramaStatementParser([line])
    assert parser.isCreditLine(line) == True

    line[0]['value'] = 'not a date'
    assert parser.isCreditLine(line) == False

def testIsBankAccountLine():
    line = [
        {'value': '2/09/2020', 'x0': 32.4, 'y0': 574.54, 'x1': 74.93, 'y1': 564.14},
        {'value': '40618', 'x0': 82.8, 'y0': 574.54, 'x1': 107.82, 'y1': 564.14},
        {'value': '83333', 'x0': 118.8,'y0': 574.54, 'x1': 143.82,'y1': 564.14},
        {'value': '00340977444','x0': 147.6,'y0': 574.54, 'x1': 202.64,'y1': 564.14},
        {'value': '58','x0': 216.0,'y0': 574.54, 'x1': 226.01,'y1': 564.14},
        {'value': 'EUR','x0': 234.0,'y0': 574.54, 'x1': 253.0,'y1': 564.14},
        {'value': '18/08/2020','x0': 270.0,'y0': 574.54, 'x1': 315.04,'y1': 564.14},
        {'value': '31/08/2020','x0': 334.8,'y0': 574.54, 'x1': 379.84,'y1': 564.14},
        {'value': '300,00 ¤','x0': 388.8,'y0': 574.54, 'x1': 438.84,'y1': 564.14},
        {'value': '0,000000 %','x0': 457.2,'y0': 574.54, 'x1': 510.24,'y1': 564.14},
        {'value': '1','x0': 514.8,'y0': 574.54, 'x1': 527.31,'y1': 564.14 }
    ]

    parser = BoursoramaStatementParser([line])
    assert parser.isBankAccountLine(line) == True
    line[1]['value'] = 'not a digit'
    assert parser.isBankAccountLine(line) == False

def testIsDate():
    parser = BoursoramaStatementParser([])
    assert parser.isDate('2/09/2020') == True
    assert parser.isDate('31/08/2020') == True
    assert parser.isDate('3a/08/2020') == False

def word(value, x0, x1, y0 = 500.0):
    return {'value': value, 'x0': x0, 'y0': y0, 'x1': x1, 'y1': y0 - 9}

"""
The builders below use the x coordinates of the 2021 layout, unless stated otherwise.
"""
def openingBalanceLine(amount, x0 = 327.0):
    return [word('SOLDE AU :', x0, x0 + 41), word('30/06/2021', 375.6, 416.2), word(amount, 515.4, 546.4)]

def closingBalanceLine(amount):
    return [word('Nouveau solde en EUR :', 145.2, 257.2), word(amount, 514.8, 546.0)]

def transactionLine(date, label, amountWord):
    return [word(date, 46.2, 87.1), word(label, 94.8, 200.0), word(date, 375.6, 416.2), amountWord]

def debitLine(date, label, amount):
    return transactionLine(date, label, word(amount, 455.0, 479.6))

def creditLine(date, label, amount):
    return transactionLine(date, label, word(amount, 521.0, 546.2))

"""
The end of the line varies, the first 6 cells do not.
"""
def bankAccountLine(*lastValues):
    line = [
        word('31/07/2021', 46.2, 87.1),
        word('12345', 96.6, 119.0),
        word('67890', 130.2, 153.0),
        word('00098765432', 165.6, 216.3),
        word('21', 236.4, 245.3),
        word('EUR', 265.8, 281.2)
    ]

    return line + [word(value, 296.0 + 40 * index, 330.0 + 40 * index) for index, value in enumerate(lastValues)]

def testParse2021Layout():

    parser = BoursoramaStatementParser(boursorama_lines_3)
    transactions = parser.parse()
    with open('./tests/files/expected-results-boursorama-3.json') as file:
        expectedData = json.loads(file.read())
    assert transactions == expectedData

def testParseLeavesTheGivenLinesUntouched():

    lines = copy.deepcopy(boursorama_lines_3)
    parser = BoursoramaStatementParser(lines)
    firstResult = parser.parse()

    assert lines == boursorama_lines_3
    assert parser.parse() == firstResult

def testDetectLayout():

    assert BoursoramaStatementParser(boursorama_lines_1).detectLayout()['name'] == '2020'
    assert BoursoramaStatementParser(boursorama_lines_2).detectLayout()['name'] == '2020'
    assert BoursoramaStatementParser(boursorama_lines_3).detectLayout()['name'] == '2021'

    # within and at the edge of the tolerance
    assert BoursoramaStatementParser([openingBalanceLine('0,00', 254.5)]).detectLayout()['name'] == '2020'
    assert BoursoramaStatementParser([openingBalanceLine('0,00', 332)]).detectLayout()['name'] == '2021'

def testParseRaisesOnAnUnknownLayout():

    parser = BoursoramaStatementParser([openingBalanceLine('0,00', 290.5), closingBalanceLine('0,00')])
    with pytest.raises(Exception, match = r'Unknown Boursorama statement layout.*290\.50.*252 \(2020\), 327 \(2021\)'):
        parser.parse()

def testParseRaisesWithoutTheOpeningBalance():

    with pytest.raises(Exception, match = 'Could not find the "SOLDE AU :" cell'):
        BoursoramaStatementParser([closingBalanceLine('0,00')]).parse()

    with pytest.raises(Exception, match = 'Could not find the "SOLDE AU :" cell'):
        BoursoramaStatementParser([[]]).parse()

def testParseRaisesWithoutTheClosingBalance():

    with pytest.raises(Exception, match = 'Could not find the closing balance'):
        BoursoramaStatementParser([openingBalanceLine('10,00')]).parse()

    # the label alone, without any amount
    with pytest.raises(Exception, match = 'Could not find the closing balance'):
        BoursoramaStatementParser([openingBalanceLine('10,00'), closingBalanceLine('10,00')[:1]]).parse()

def testParseChecksTheBalance():

    lines = [
        openingBalanceLine('1.003,07'),
        bankAccountLine('1/1'),
        debitLine('01/07/2021', 'CARTE PAPETERIE', '40,10'),
        creditLine('02/07/2021', 'VIR SEPA', '15,30')
    ]

    transactions = BoursoramaStatementParser(lines + [closingBalanceLine('978,27')]).parse()
    assert [transaction['value'] for transaction in transactions] == [-40.1, 15.3]

    # one cent off is already too much
    for closingBalance in ('978,26', '978,28', '1.058,47'):
        with pytest.raises(Exception, match = 'do not match the statement balance'):
            BoursoramaStatementParser(lines + [closingBalanceLine(closingBalance)]).parse()

def testParseChecksTheBalanceOnThe2020Layout():

    # drop a transaction row
    lines = [line for line in boursorama_lines_1 if not (len(line) == 4 and line[1]['value'] == 'BRS80')]
    assert len(lines) == len(boursorama_lines_1) - 1

    with pytest.raises(Exception, match = 'do not match the statement balance'):
        BoursoramaStatementParser(lines).parse()

def testExtractClosingBalanceIgnoresTheGroupedFees():

    line = [
        word('Nouveau solde en EUR :', 145.2, 257.2, 158.4),
        word('3,15', 464.4, 480.4, 149.0),
        word('1.410,62', 514.8, 546.0, 158.6),
        word('8,85', 529.8, 545.8, 149.0)
    ]

    assert BoursoramaStatementParser([]).extractClosingBalance([line]) == 1410.62

def testMergeLabelWords():

    parser = BoursoramaStatementParser([])
    parser.columnBoundaries = BoursoramaStatementParser.LAYOUTS[1]['columns']

    date = word('01/07/2021', 46.2, 87.1)
    dateValeur = word('01/07/2021', 375.6, 416.2)
    amount = word('13,37', 455.0, 479.6)

    assert parser.mergeLabelWords([
        date, word('CARTE', 94.8, 120.0), word('99', 122.0, 131.0), word('PAPETERIE', 133.0, 180.0), dateValeur, amount
    ]) == [date, word('CARTE 99 PAPETERIE', 94.8, 180.0), dateValeur, amount]

    # a split continuation line becomes a single cell
    assert parser.mergeLabelWords([word('Réf', 112.2, 124.0), word(':', 126.0, 127.9), word('ABC', 130.2, 150.0)]) == [
        word('Réf : ABC', 112.2, 150.0)
    ]

    # nothing to merge
    singleLabelLine = [date, word('CARTE', 94.8, 120.0), dateValeur, amount]
    assert parser.mergeLabelWords(singleLabelLine) == singleLabelLine
    assert parser.mergeLabelWords([]) == []

    # the account number cells are in the label column but have to stay apart
    assert parser.mergeLabelWords(bankAccountLine('1/1')) == bankAccountLine('1/1')

def testIsBankAccountLineWhateverItsLength():

    parser = BoursoramaStatementParser([])

    for lastValues in (
        ('du 01/07/2021 au 30/07/2021', '450,00 €', '7,250000 %', '1/2'),
        ('du 01/07/2021', 'au 30/07/2021', '450,00 €', '7,250000 %', '1/2'),
        ('du 01/07/2021', 'au 30/07/2021', '450,00', '€', '7,250000 %', '1/2')
    ):
        line = bankAccountLine(*lastValues)
        assert len(line) == 6 + len(lastValues)
        assert parser.isBankAccountLine(line) == True
        assert parser.extractBankAccount(line) == '12345 67890 00098765432 21'

    assert parser.isBankAccountLine(bankAccountLine()[:5]) == False
    assert parser.isBankAccountLine(debitLine('01/07/2021', 'CARTE', '1,11')) == False

def testRepairText():

    parser = BoursoramaStatementParser([])

    assert parser.repairText('RØf : crŁme d’Isigny') == "Réf : crème d'Isigny"
    assert parser.repairText('fŒte oø') == 'fête où'
    assert parser.repairText('(cid:224) bient(cid:244)t, 5 (cid:128)') == 'à bientôt, 5 €'
    assert parser.repairText('CARTE 99 PAPETERIE CB*0000') == 'CARTE 99 PAPETERIE CB*0000'

    # a decoded character must not be mapped a second time
    assert parser.repairText('(cid:146)') == '’'

    # not a Windows-1252 byte
    assert parser.repairText('(cid:129) (cid:300)') == '(cid:129) (cid:300)'
