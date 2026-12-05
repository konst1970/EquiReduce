/-
EquiReduce CSPR statement extractor.

This text is appended, without imports, to a temporary copy of the Lean file
being analysed; the copy must already import Mathlib (or at least `Lean` and
`Mathlib.Data.Real.Basic`). EquiReduce then appends

  #eval EquiReduceCSPRExtract.run "<output.json>" <last source line>

The extractor reads elaborated theorem types, never source text. It visits the
theorems declared in the current file up to the last source line, sorts them
by position and writes one JSON document (format `equireduce-cspr-extract`,
version 1). Every subterm outside the supported real-arithmetic fragment
becomes an opaque atom; every unsupported proposition or binder makes the
theorem `unsupported` with a reason. Nothing here adds theorems or axioms.
-/

-- `meta`: in files of the module system the extractor may only use meta code.
meta section EquiReduceCSPRExtractSection

open Lean Meta Elab

namespace EquiReduceCSPRExtract

structure ExtractState where
  vars : Array FVarId := #[]
  binderOf : Array Nat := #[]
  atoms : Array Expr := #[]
  atomJson : Array Json := #[]

abbrev ExtractM := StateT ExtractState (ExceptT String MetaM)

def isRealType (e : Expr) : Bool :=
  e.consumeMData.isConstOf ``Real

def rawNat? (e : Expr) : Option Nat :=
  match e.consumeMData with
  | .lit (.natVal n) => some n
  | e =>
    if e.isAppOfArity ``OfNat.ofNat 3 then
      match (e.getArg! 1).consumeMData with
      | .lit (.natVal n) => some n
      | _ => none
    else none

def pretty (e : Expr) : MetaM String := do
  return (← ppExpr e).pretty 1000000

/-- Text that re-elaborates to the same term outside the original file:
full constant names, explicit numeral types and no notation. Notation is
switched off entirely because Lean cannot hide only scoped notation (such as
`π` after `open Real`), which would mean something else in another file. -/
def restatable (e : Expr) : MetaM String := do
  let f ← withOptions
    (fun o => ((o.setBool `pp.fullNames true).setBool `pp.numericTypes true).setBool
      `pp.notation false)
    (ppExpr e)
  return f.pretty 1000000

def mkNum (num : Int) (den : Nat) : Json :=
  let g := Nat.gcd num.natAbs den
  Json.mkObj [("op", "num"), ("num", toJson (num / (g : Int))), ("den", toJson (den / g))]

def binderInfoText : BinderInfo → String
  | .default => "default"
  | .implicit => "implicit"
  | .strictImplicit => "strict_implicit"
  | .instImplicit => "inst_implicit"

def erAtom (e : Expr) : ExtractM Json := do
  let type ← instantiateMVars (← inferType e)
  unless isRealType type do
    throwThe String s!"term `{← pretty e}` has type `{← pretty type}`, not ℝ"
  let st ← get
  if let some k := st.atoms.findIdx? (· == e) then
    return Json.mkObj [("op", "atom"), ("id", toJson k)]
  let deps := (st.vars.zip st.binderOf).filterMap fun (v, b) =>
    if e.containsFVar v then some b else none
  let k := st.atoms.size
  let entry := Json.mkObj
    [("id", toJson k), ("text", toJson (← restatable e)), ("depends_on", toJson deps)]
  set { st with atoms := st.atoms.push e, atomJson := st.atomJson.push entry }
  return Json.mkObj [("op", "atom"), ("id", toJson k)]

partial def erTerm (e : Expr) : ExtractM Json := do
  let e := e.consumeMData
  if let .fvar id := e then
    let st ← get
    if let some i := st.vars.findIdx? (· == id) then
      return Json.mkObj [("op", "var"), ("binder", toJson st.binderOf[i]!)]
  if e.isAppOfArity ``OfNat.ofNat 3 && isRealType (e.getArg! 0) then
    if let some n := rawNat? (e.getArg! 1) then
      return mkNum n 1
  if e.isAppOfArity ``OfScientific.ofScientific 5 && isRealType (e.getArg! 0) then
    if let (some m, some x) := (rawNat? (e.getArg! 2), rawNat? (e.getArg! 4)) then
      if (e.getArg! 3).consumeMData.isConstOf ``Bool.true then
        return mkNum m (10 ^ x)
      else
        return mkNum (m * 10 ^ x) 1
  for (fn, op) in [(``HAdd.hAdd, "add"), (``HSub.hSub, "sub"),
                   (``HMul.hMul, "mul"), (``HDiv.hDiv, "div")] do
    if e.isAppOfArity fn 6 && isRealType (e.getArg! 0) && isRealType (e.getArg! 1)
        && isRealType (e.getArg! 2) then
      let lhs ← erTerm (e.getArg! 4)
      let rhs ← erTerm (e.getArg! 5)
      return Json.mkObj [("op", op), ("args", Json.arr #[lhs, rhs])]
  for (fn, op) in [(``Neg.neg, "neg"), (``Inv.inv, "inv")] do
    if e.isAppOfArity fn 3 && isRealType (e.getArg! 0) then
      let arg ← erTerm (e.getArg! 2)
      return Json.mkObj [("op", op), ("args", Json.arr #[arg])]
  if e.isAppOfArity ``HPow.hPow 6 && isRealType (e.getArg! 0)
      && (e.getArg! 1).consumeMData.isConstOf ``Nat && isRealType (e.getArg! 2) then
    if let some n := rawNat? (e.getArg! 5) then
      let base ← erTerm (e.getArg! 4)
      return Json.mkObj [("op", "pow"), ("args", Json.arr #[base]), ("exponent", toJson n)]
  erAtom e

def relation (op : String) (lhs rhs : Expr) : ExtractM Json := do
  let l ← erTerm lhs
  let r ← erTerm rhs
  return Json.mkObj [("op", op), ("args", Json.arr #[l, r])]

def requireReal (type : Expr) : ExtractM Unit := do
  unless isRealType type do
    throwThe String s!"relation over type `{← pretty type}`, only ℝ is supported"

partial def erFormula (e : Expr) : ExtractM Json := do
  let e := e.consumeMData
  if e.isAppOfArity ``And 2 then
    let l ← erFormula (e.getArg! 0)
    let r ← erFormula (e.getArg! 1)
    return Json.mkObj [("op", "and"), ("args", Json.arr #[l, r])]
  for (fn, op) in [(``Eq, "eq"), (``Ne, "ne")] do
    if e.isAppOfArity fn 3 then
      requireReal (e.getArg! 0)
      return ← relation op (e.getArg! 1) (e.getArg! 2)
  for (fn, op) in [(``LE.le, "le"), (``LT.lt, "lt"), (``GE.ge, "ge"), (``GT.gt, "gt")] do
    if e.isAppOfArity fn 4 then
      requireReal (e.getArg! 0)
      return ← relation op (e.getArg! 2) (e.getArg! 3)
  for (fn, what) in [(``Or, "disjunction"), (``Iff, "logical equivalence"),
                     (``Not, "negation"), (``Exists, "existential quantifier"),
                     (``True, "constant proposition"), (``False, "constant proposition")] do
    if e.isAppOf fn then
      throwThe String s!"{what} `{← pretty e}` is not supported"
  if e.isForall then
    throwThe String s!"implication or universal quantifier `{← pretty e}` is not supported"
  throwThe String s!"proposition `{← pretty e}` is not supported"

def erTheorem (type : Expr) : MetaM (List (String × Json)) := do
  let typeText ← pretty type
  let statementText ← restatable type
  forallTelescope type fun xs body => do
    let mut st : ExtractState := {}
    let mut kinds : Array String := #[]
    let mut reason : Option String := none
    for x in xs, i in [0:xs.size] do
      let decl ← x.fvarId!.getDecl
      if isRealType decl.type then
        st := { st with vars := st.vars.push x.fvarId!, binderOf := st.binderOf.push i }
        kinds := kinds.push "real"
      else if ← isProp decl.type then
        kinds := kinds.push "hypothesis"
      else
        kinds := kinds.push "other"
        if reason.isNone then
          reason := some s!"binder `{decl.userName}` has type `{← pretty decl.type}`, only ℝ variables and hypotheses are supported"
    let mut binders : Array Json := #[]
    for x in xs, i in [0:xs.size] do
      let decl ← x.fvarId!.getDecl
      let mut fields : List (String × Json) :=
        [("name", toJson decl.userName.eraseMacroScopes.toString),
         ("binder_info", toJson (binderInfoText decl.binderInfo)),
         ("kind", toJson kinds[i]!),
         ("type_text", toJson (← pretty decl.type))]
      if kinds[i]! == "hypothesis" then
        match ← ((erFormula decl.type).run st).run with
        | .ok (j, st') =>
          st := st'
          fields := fields ++ [("formula", j)]
        | .error msg =>
          if reason.isNone then
            reason := some s!"hypothesis `{decl.userName}`: {msg}"
      binders := binders.push (Json.mkObj fields)
    let mut conclusion := Json.null
    match ← ((erFormula body).run st).run with
    | .ok (j, st') =>
      st := st'
      conclusion := j
    | .error msg =>
      if reason.isNone then
        reason := some s!"conclusion: {msg}"
    if reason.isSome then
      conclusion := Json.null
    let status := if reason.isNone then "supported" else "unsupported"
    return [("status", toJson status), ("reason", toJson reason),
            ("type_text", toJson typeText), ("statement_text", toJson statementText),
            ("binders", Json.arr binders),
            ("conclusion", conclusion), ("atoms", Json.arr st.atomJson)]

def run (output : String) (lastLine : Nat) : Command.CommandElabM Unit := do
  let env ← getEnv
  let mut items : Array (Nat × String × Json) := #[]
  for (name, info) in env.constants.map₂.toList do
    let .thmInfo thm := info | continue
    if Meta.isInstanceCore env name then continue
    let isPrivate := isPrivateName name
    let userName := (privateToUserName? name).getD name
    if !isPrivate && name.isInternalDetail then continue
    let some ranges ← findDeclarationRanges? name | continue
    let line := ranges.range.pos.line
    if line > lastLine then continue
    let unsupported (why : String) : List (String × Json) :=
      [("status", toJson "unsupported"), ("reason", toJson why),
       ("type_text", toJson ""), ("statement_text", toJson ""), ("binders", Json.arr #[]),
       ("conclusion", Json.null), ("atoms", Json.arr #[])]
    let fields ← if isPrivate then
        pure (unsupported "private theorems cannot be restated in another file")
      else if !thm.levelParams.isEmpty then
        pure (unsupported "universe-polymorphic theorems are not supported")
      else
        Command.liftTermElabM (erTheorem thm.type)
    let entry := Json.mkObj <|
      [("name", toJson userName.toString), ("line", toJson line),
       ("column", toJson ranges.range.pos.column),
       ("end_line", toJson ranges.range.endPos.line),
       ("end_column", toJson ranges.range.endPos.column)] ++ fields
    items := items.push (line, userName.toString, entry)
  let sorted := items.qsort fun a b => a.1 < b.1 || (a.1 == b.1 && a.2.1 < b.2.1)
  let document := Json.mkObj
    [("format", toJson "equireduce-cspr-extract"), ("version", toJson (1 : Nat)),
     ("lean_version", toJson Lean.versionString),
     ("theorems", Json.arr (sorted.map (·.2.2)))]
  IO.FS.writeFile output (document.pretty ++ "\n")

end EquiReduceCSPRExtract

end EquiReduceCSPRExtractSection
