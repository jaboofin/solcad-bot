import time
import krakenex

class ExecutionAgent:
    def __init__(self, api_key: str|None, api_secret: str|None, paper: bool=True):
        self.paper = paper
        if not paper:
            self.api = krakenex.API(key=api_key, secret=api_secret)
        else:
            self.api = None

    def market_buy(self, pair: str, volume: float):
        if self.paper:
            return {"txid":"paper-"+str(time.time())}
        resp = self.api.query_private('AddOrder', {
            "pair": pair, "type":"buy", "ordertype":"market", "volume": str(volume)
        })
        if resp.get("error"): raise RuntimeError(resp["error"])
        return {"txid": resp["result"]["txid"][0]}

    def place_stop(self, pair: str, volume: float, stop_price: float):
        if self.paper: return {"ok": True}
        resp = self.api.query_private('AddOrder', {
            "pair": pair, "type":"sell", "ordertype":"stop-loss", "price": str(stop_price), "volume": str(volume)
        })
        if resp.get("error"): raise RuntimeError(resp["error"])
        return {"ok": True}

    def place_tp(self, pair: str, volume: float, tp_price: float):
        if self.paper: return {"ok": True}
        resp = self.api.query_private('AddOrder', {
            "pair": pair, "type":"sell", "ordertype":"take-profit", "price": str(tp_price), "volume": str(volume)
        })
        if resp.get("error"): raise RuntimeError(resp["error"])
        return {"ok": True}
