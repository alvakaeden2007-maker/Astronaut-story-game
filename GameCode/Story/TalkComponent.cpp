#include "TalkComponent.h"

#include "DialogueSubsystem.h"
#include "Engine/DataTable.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "StoryStateSubsystem.h"

void UTalkComponent::Interact_Implementation(AActor* InstigatorActor)
{
	UGameInstance* GI = GetWorld() ? GetWorld()->GetGameInstance() : nullptr;
	if (!GI || !Dialogue)
	{
		return;
	}
	FName Row = StartRow;
	if (!AlternateStartFlag.IsNone() && !AlternateStartRow.IsNone())
	{
		if (const UStoryStateSubsystem* State = GI->GetSubsystem<UStoryStateSubsystem>())
		{
			if (State->HasFlag(AlternateStartFlag))
			{
				Row = AlternateStartRow;
			}
		}
	}
	if (UDialogueSubsystem* DialogueSystem = GI->GetSubsystem<UDialogueSubsystem>())
	{
		DialogueSystem->StartDialogue(Dialogue, Row, GetOwner());
	}
}
