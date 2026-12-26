from sqlalchemy.orm import Session


def salvar_objeto(session: Session, obj, *, commit: bool = True):

    session.add(obj)
    if commit:
        session.commit()
        session.refresh(obj)
    else:
        session.flush()
    return obj


def atualizar_objeto(
    session: Session,
    objeto,
    dados,
    *,
    campos_permitidos: set[str] | None = None,
    commit: bool = True,
):
    for campo, valor in dados.model_dump(
        exclude_unset=True
    ).items():
        if campos_permitidos is not None and campo not in campos_permitidos:
            continue

        setattr(objeto, campo, valor)

    if commit:
        session.commit()
        session.refresh(objeto)
    else:
        session.flush()

    return objeto


def deletar_objeto(session: Session, objeto, *, commit: bool = True):
    session.delete(objeto)
    if commit:
        session.commit()
    else:
        session.flush()

    return objeto