class Mensaje:
    ROLES_VALIDOS = ("system", "user", "assistant")

    def __init__(self, rol, contenido):
        self.rol = rol
        self.contenido = contenido

    def tokens(self):
        return len(self.contenido.split())

    def a_dict(self):
        return {"role": self.rol, "content": self.contenido}

    def __str__(self):
        return f"[{self.rol}] {self.contenido}"


class Conversacion:
    def __init__(self, max_tokens):
        self.max_tokens = max_tokens
        self.__mensajes = []

    def agregar(self, rol, contenido):
        if rol not in Mensaje.ROLES_VALIDOS:
            return False
        msg = Mensaje(rol, contenido)
        self.__mensajes.append(msg)
        self._recortar()
        return True

    def __iadd__(self, tupla):
        rol, contenido = tupla
        self.agregar(rol, contenido)
        return self

    def tokens_totales(self):
        return sum(m.tokens() for m in self.__mensajes)

    def _recortar(self):
        while self.tokens_totales() > self.max_tokens:
            for idx, m in enumerate(self.__mensajes):
                if m.rol != "system":
                    self.__mensajes.pop(idx)
                    break
            else:
                break

    def __len__(self):
        return len(self.__mensajes)

    def __contains__(self, palabra):
        palabra_lower = palabra.lower()
        return any(palabra_lower in m.contenido.lower() for m in self.__mensajes)

    def para_api(self):
        return [m.a_dict() for m in self.__mensajes]

    def __str__(self):
        return "\n".join(str(m) for m in self.__mensajes)