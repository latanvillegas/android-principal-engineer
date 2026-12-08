"""Bounded XML tree reader; forbid DTDs and entities at the parser boundary."""
from xml.etree.ElementTree import TreeBuilder
from xml.parsers import expat


def parse_xml(raw, *, max_bytes=2 * 1024 * 1024, max_depth=64, max_elements=20000):
    if not isinstance(raw, (bytes, str)):
        raise ValueError('Expected XML bytes or text')
    if not 0 < len(raw) <= max_bytes or (isinstance(raw, str) and len(raw.encode('utf-8')) > max_bytes):
        raise ValueError('XML byte budget exceeded')
    parser = expat.ParserCreate(namespace_separator='}')
    builder = TreeBuilder()
    depth = count = 0

    def forbidden(*args):
        raise ValueError('DTD/entity prohibited')

    def qname(name):
        return '{' + name if '}' in name else name

    def start(name, attrs):
        nonlocal depth, count
        depth += 1
        count += 1
        if depth > max_depth or count > max_elements:
            raise ValueError('XML complexity budget exceeded')
        builder.start(qname(name), {qname(k): v for k, v in attrs.items()})

    def end(name):
        nonlocal depth
        builder.end(qname(name))
        depth -= 1

    parser.StartDoctypeDeclHandler = forbidden
    parser.EntityDeclHandler = forbidden
    parser.ExternalEntityRefHandler = forbidden
    parser.SetParamEntityParsing(expat.XML_PARAM_ENTITY_PARSING_NEVER)
    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = builder.data
    try:
        parser.Parse(raw, True)
        return builder.close()
    except (expat.ExpatError, LookupError, UnicodeError) as exc:
        raise ValueError('Invalid XML') from exc
