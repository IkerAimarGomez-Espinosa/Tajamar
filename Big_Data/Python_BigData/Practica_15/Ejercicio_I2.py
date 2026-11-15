class CuotaEquipo:
    peticiones_rechazadas = 0

    def __init__(self, equipo, limite_tokens):
        self.equipo = equipo
        self.limite_tokens = limite_tokens
        self.__consumos = []

    def consumido(self):
        return sum(tokens for caso, tokens in self.__consumos)

    def restante(self):
        return self.limite_tokens - self.consumido()

    def registrar(self, caso_uso, tokens):
        if tokens <= self.restante():
            self.__consumos.append((caso_uso, tokens))
            return True
        else:
            CuotaEquipo.peticiones_rechazadas += 1
            return False

    def porcentaje(self):
        if self.limite_tokens == 0:
            return 0.0
        return round((self.consumido() / self.limite_tokens) * 100, 1)

    def top_caso_uso(self):
        if not self.__consumos:
            return None
        totales = {}
        for caso, tokens in self.__consumos:
            totales[caso] = totales.get(caso, 0) + tokens
        return max(totales, key=totales.get)

    def __bool__(self):
        return self.restante() > 0

    def __lt__(self, otro):
        return self.porcentaje() < otro.porcentaje()

    def __str__(self):
        pct = self.porcentaje()
        bloques = int(pct // 10)
        barra = "#" * bloques + "." * (10 - bloques)
        return f"{self.equipo:<10} [{barra}] {pct} %"