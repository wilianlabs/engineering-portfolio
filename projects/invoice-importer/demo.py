"""Gera apenas e-mails e documentos sintéticos de teste, sem validade fiscal."""
from email.message import EmailMessage
from pathlib import Path


def xml(number='1', total='123.45'):
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<nfeProc xmlns="http://www.portalfiscal.inf.br/nfe"><NFe><infNFe Id="NFe{'0'*43+number}">
<ide><nNF>{number}</nNF><dhEmi>2026-01-10T10:00:00-03:00</dhEmi><tpAmb>2</tpAmb></ide>
<emit><xNome>Fornecedor Fictício</xNome></emit><dest><xNome>Destinatário Demonstração</xNome></dest>
<total><ICMSTot><vNF>{total}</vNF></ICMSTot></total></infNFe></NFe></nfeProc>'''.encode()


def message(payload, name='nota.xml'):
    msg = EmailMessage()
    msg['From'] = 'fornecedor@example.invalid'
    msg['To'] = 'contas@example.invalid'
    msg['Subject'] = 'DOCUMENTO SINTÉTICO - SEM VALIDADE FISCAL'
    msg.set_content('Exemplo de portfólio. Não é documento fiscal autorizado.')
    msg.add_attachment(payload, maintype='application', subtype='xml', filename=name)
    return msg.as_bytes()


def generate(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    examples = {'01-valida.eml': message(xml()), '02-repetida.eml': message(xml()),
                '03-conflito.eml': message(xml(total='999.00')),
                '04-invalida.eml': message(xml('2', 'NaN')),
                '05-sem-ocr.eml': message(b'PDF SINTETICO', 'recibo.pdf')}
    for name, data in examples.items():
        with (folder/name).open('xb') as file:
            file.write(data)


if __name__ == '__main__':
    generate('data/inbox')
    print('Cinco e-mails sintéticos criados em data/inbox.')
