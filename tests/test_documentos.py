from toolbox.core import documentos as d

def test_cnpj_numerico_valido():
    assert d.validar_cnpj("11.222.333/0001-81")
    assert not d.validar_cnpj("11.222.333/0001-82")

def test_cnpj_alfanumerico():
    assert d.validar_cnpj("12.ABC.345/01DE-35")
    assert d.validar_cnpj("12abc34501de35")          # minúsculas aceitas
    assert not d.validar_cnpj("12ABC34501DE36")

def test_cnpj_repetido_e_tamanho_invalidos():
    assert not d.validar_cnpj("00000000000000")
    assert not d.validar_cnpj("1122233300018")

def test_cpf():
    assert d.validar_cpf("529.982.247-25")
    assert not d.validar_cpf("529.982.247-24")
    assert not d.validar_cpf("111.111.111-11")

def test_formatar():
    assert d.formatar_cnpj("11222333000181") == "11.222.333/0001-81"
    assert d.formatar_cnpj("12ABC34501DE35") == "12.ABC.345/01DE-35"
    assert d.formatar_cpf("52998224725") == "529.982.247-25"
    assert d.formatar_cnpj("123") == "123"

def test_normalizar_cnpj_zeros_perdidos():
    assert d.normalizar_cnpj(1222333000181.0) == "01222333000181"
    assert d.normalizar_cnpj("1222333000181") == "01222333000181"
    assert d.normalizar_cnpj("12.abc.345/01de-35") == "12ABC34501DE35"
