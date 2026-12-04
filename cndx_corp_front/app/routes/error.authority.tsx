export async function loader(){
    return null;
} 

export default function AutorityError(){
    return <div style={{
        textAlign: "center",
        fontSize: "20px",
        marginTop:"20px"}}>アクセス権限がありません</div>;
}