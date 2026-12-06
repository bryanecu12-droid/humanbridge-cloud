"""HumanAI Guide: fixed educational scenarios, no model calls or personal data."""
LANGUAGES=("es","en","pt")
TOPICS={
"donations":(
("¿Cómo funciona una campaña condicionada?","Define un objetivo bruto, un plazo y una finalidad verificable. Si se alcanza el objetivo, el proveedor autorizado debe confirmar la liquidación; si falla, debe gestionar las devoluciones previstas. Esta demo no recibe aportaciones."),
("How does conditional fundraising work?","Define a gross target, deadline and verifiable purpose. An authorized provider must confirm settlement or handle applicable refunds. This demo accepts no contributions."),
("Como funciona uma campanha condicionada?","Defina um objetivo bruto, um prazo e uma finalidade verificável. Um prestador autorizado deve confirmar a liquidação ou gerir os reembolsos previstos. Esta demonstração não recebe contribuições.")),
"credit":(
("¿Cómo comparar préstamos?","Compara TAE, importe total a devolver, plazo, comisiones y consecuencias del impago. La plataforma no concede préstamos ni evalúa tu solvencia."),
("How can I compare loans?","Compare APR, total repayment, term, fees and consequences of default. The platform does not grant loans or assess creditworthiness."),
("Como comparar empréstimos?","Compare TAEG, montante total a reembolsar, prazo, comissões e consequências do incumprimento. A plataforma não concede empréstimos nem avalia solvabilidade.")),
"estate":(
("¿Qué comprobar antes de comprar una vivienda?","Revisa titularidad y cargas, estado técnico, gastos de comunidad, impuestos y financiación. Solicita asesoramiento profesional independiente. No hay compraventas disponibles."),
("What should I check before buying a home?","Review title and liens, building condition, community fees, taxes and financing. Obtain independent professional advice. No property transactions are available."),
("O que verificar antes de comprar uma casa?","Verifique titularidade e ónus, estado técnico, despesas de condomínio, impostos e financiamento. Procure aconselhamento profissional independente. Não há transações disponíveis.")),
"token":(
("¿Qué es HUM?","HUM es una propuesta de token de utilidad todavía no emitido. No tiene precio, dirección de contrato verificable ni rentabilidad garantizada. No envíes dinero para adquirirlo."),
("What is HUM?","HUM is a proposed utility token that has not been issued. It has no price, verified contract address or guaranteed returns. Do not send money to acquire it."),
("O que é HUM?","HUM é uma proposta de token de utilidade ainda não emitido. Não tem preço, endereço de contrato verificado nem rendibilidade garantida. Não envie dinheiro para o adquirir.")),
"security":(
("¿Cómo proteger mi cuenta?","Usa contraseñas únicas, doble factor y comprueba el dominio antes de iniciar sesión. Nunca compartas códigos, claves privadas ni frases de recuperación. Esta web no admite cuentas ni carteras."),
("How do I protect my account?","Use unique passwords, two-factor authentication and verify the domain. Never share codes, private keys or recovery phrases. This website accepts no accounts or wallets."),
("Como proteger a minha conta?","Use palavras-passe únicas, autenticação de dois fatores e confirme o domínio. Nunca partilhe códigos, chaves privadas ou frases de recuperação. Este site não aceita contas nem carteiras.")),
"business":(
("¿Cómo preparar una organización?","Describe la finalidad, responsables, presupuesto, evidencias y calendario. Publica información verificable sin datos sensibles de terceros. Las solicitudes reales todavía no están habilitadas."),
("How can I prepare an organization?","Describe its purpose, responsible parties, budget, evidence and timeline. Publish verifiable information without sensitive third-party data. Real applications are not enabled."),
("Como preparar uma organização?","Descreva a finalidade, responsáveis, orçamento, evidências e calendário. Publique informação verificável sem dados sensíveis de terceiros. As candidaturas reais não estão ativadas.")),
"availability":(
("¿Qué puedo hacer ahora en HumanBridge?","Explorar los departamentos y consultar esta guía. El portal público es informativo: no admite registros, pagos, créditos, transacciones inmobiliarias ni emisión de tokens."),
("What can I do in HumanBridge today?","Explore departments and read this guide. The public portal is informational: no registration, payments, loans, property transactions or token issuance."),
("O que posso fazer agora na HumanBridge?","Explorar os departamentos e consultar este guia. O portal público é informativo: sem registos, pagamentos, empréstimos, transações imobiliárias ou emissão de tokens."))
}
def guide(lang,topic=None):
    if lang not in LANGUAGES or (topic is not None and topic not in TOPICS):
        raise ValueError("Unsupported selection")
    i=LANGUAGES.index(lang)
    result={"version":"6.2","engine":"local_curated","external_ai_enabled":False,"financial_operations_enabled":False,
            "topics":[{"id":k,"question":v[i][0]} for k,v in TOPICS.items()]}
    if topic is not None:
        result.update(topic=topic,answer=TOPICS[topic][i][1])
    return result
def self_check():
    n=0
    for lang in LANGUAGES:
        for topic in TOPICS:
            r=guide(lang,topic)
            if not r["answer"] or r["external_ai_enabled"] or r["financial_operations_enabled"] or len(r["topics"])!=len(TOPICS):
                raise RuntimeError("HumanAI invariant failure")
            n+=1
    for lang,topic in [("xx","donations"),("es","unknown"),("es","")]:
        try: guide(lang,topic)
        except ValueError: n+=1
        else: raise RuntimeError("HumanAI invalid selection accepted")
    return n
if self_check()!=24: raise RuntimeError("HumanAI self-check failed")
